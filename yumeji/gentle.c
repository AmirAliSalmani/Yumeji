// gentle.c   a few small things that Ghostty has no setting for. It stands in front of a few public functions of GTK and EGL:
// 1. Ghostty draws the valley 30 times a second instead of 60 as long as only the picture moves. The moment you type, scroll, click or drag, every single picture comes again.
//    No request for a picture gets lost: one that comes too early is only put off by a few thousandths of a second.
// 2. A window opened with Ctrl+N becomes as large as the others. Ghostty itself forgets its size there and takes a makeshift one, which is too small for the valley.
// 3. Ghostty 1.4 draws on a thread of its own and begins every picture 8 thousandths of a second after the last one, however slow the screen is. There that thread waits a moment longer, and a key or a click ends its waiting at once.
// gcc -O2 -shared -fPIC -o gentle.so gentle.c      Used with LD_PRELOAD. Without it everything works, too, only with 60 pictures and with smaller windows after Ctrl+N
#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

typedef void *P;
#define FROM extern __attribute__((weak))      // weak: where a small shell script starts Ghostty, the script can be loaded with it, too
FROM int64_t g_get_monotonic_time(void);
FROM unsigned g_timeout_add_full(int, unsigned, int (*)(P), P, void (*)(P));
FROM P g_object_get_data(P, const char *), g_object_ref(P);
FROM void g_object_set_data_full(P, const char *, P, void (*)(P)), g_object_unref(P);
FROM const char *g_type_name_from_instance(P);
FROM unsigned long g_signal_connect_data(P, const char *, void (*)(void), P, P, int);
FROM P gtk_event_controller_legacy_new(void), gtk_widget_get_root(P), gtk_widget_get_frame_clock(P);
FROM void gtk_event_controller_set_propagation_phase(P, int), gtk_widget_add_controller(P, P);
FROM int gdk_event_get_event_type(P), gdk_event_get_modifier_state(P), gtk_widget_get_mapped(P);
FROM void gdk_frame_clock_get_refresh_info(P, int64_t, int64_t *, int64_t *);
FROM void g_mutex_lock(P), g_mutex_unlock(P), g_cond_broadcast(P);
FROM int g_cond_wait_until(P, P, int64_t);

enum { MOTION = 1, ENTER = 6, LEAVE = 7, BUTTONS = 0x1f00 };      // from GdkEventType and GdkModifierType: moving the mouse without a button changes nothing in the text
static const int64_t STEP = 33333, SLACK = 2000, AWAKE = 400000;      // microseconds
static int64_t touched = -400000;
static struct { P p; unsigned i[2]; } door, bell;      // a GMutex and a GCond: whoever waits in pace() hears the bell
static void (*draw)(P);
struct area { int64_t drawn, shown; unsigned waiting; };      // when its last picture was drawn, and when it was on the screen; is one put off?

__attribute__((constructor)) static void begin(void) { if (g_object_unref) unsetenv("LD_PRELOAD"); }      // this is Ghostty: your shell and your programs never see it

static int event(P c, P e, P x) {
    (void)c, (void)x;
    int t = gdk_event_get_event_type(e);
    if ((t != MOTION && t != ENTER && t != LEAVE) || (gdk_event_get_modifier_state(e) & BUTTONS)) {
        g_mutex_lock(&door);
        touched = g_get_monotonic_time();
        g_cond_broadcast(&bell);
        g_mutex_unlock(&door);
    }
    return 0;      // it only watches, every event goes on as usual
}

static void listen(P w) {
    P root = gtk_widget_get_root(w);
    if (!root || g_object_get_data(root, "gentle-ear")) return;
    P ear = gtk_event_controller_legacy_new();
    gtk_event_controller_set_propagation_phase(ear, 1);
    g_signal_connect_data(ear, "event", (void (*)(void))event, 0, 0, 0);
    gtk_widget_add_controller(root, ear);
    g_object_set_data_full(root, "gentle-ear", ear, 0);
}

static int64_t next(P w, int64_t now, int64_t *every) {      // when will a picture be on the screen that is drawn now? every: the rhythm of the screen
    int64_t t = 0;
    P clock = gtk_widget_get_frame_clock(w);
    *every = 0;
    if (clock) gdk_frame_clock_get_refresh_info(clock, now, every, &t);
    if (*every <= 0) *every = 16667;
    return t > now ? t : now + *every;
}

static int later(P w) {
    struct area *a = g_object_get_data(w, "gentle");
    int64_t every;
    a->waiting = 0;
    a->drawn = g_get_monotonic_time();
    a->shown = next(w, a->drawn, &every);
    draw(w);
    return 0;
}

void gtk_gl_area_queue_render(P w) {
    if (!draw) draw = (void (*)(P))dlsym(RTLD_NEXT, "gtk_gl_area_queue_render");
    struct area *a = g_object_get_data(w, "gentle");
    if (!a) {
        if (!(a = calloc(1, sizeof *a))) {
            draw(w);
            return;
        }
        g_object_set_data_full(w, "gentle", a, free);
    }
    listen(w);
    int64_t now = g_get_monotonic_time(), every, t = next(w, now, &every);
    if (now - touched < AWAKE || (t - a->shown >= STEP - every / 2 && now - a->drawn >= STEP - SLACK)) {
        a->drawn = now;
        a->shown = t;
        draw(w);
    } else if (!a->waiting) {      // too early for the next one: it is drawn right after the screen has shown the last one
        int64_t wait = a->shown + STEP - every - now, least = a->drawn + STEP - SLACK - now;
        if (wait < least) wait = least;
        a->waiting = g_timeout_add_full(0, wait > 0 ? (unsigned)(wait / 1000 + 1) : 1, later, g_object_ref(w), g_object_unref);
    }
}

// Ghostty 1.4: its drawing thread asks for the size of the picture before each one, and calls glFinish after it
typedef void (*F)(void);
static void (*finish)(void), (*get)(unsigned, int *);
static int64_t beat, rhythm;      // a moment in which the screen shows a new picture, and how long it is until the next one
static _Thread_local int64_t began, work;      // when this thread began with its last picture, and how long it needs for one
static _Thread_local int done;

static void pace(void) {
    done = 0;
    int64_t now = g_get_monotonic_time(), start = began + STEP;
    g_mutex_lock(&door);
    if (rhythm > 0) {      // so that it is finished half a beat before the screen wants it: then every picture stays there equally long
        int64_t off = (start + work + rhythm / 2 - beat) % rhythm;
        if (off < 0) off += rhythm;
        start += off > rhythm / 2 ? rhythm - off : -off;
    }
    while (now < start && now - touched >= AWAKE && g_cond_wait_until(&bell, &door, start)) now = g_get_monotonic_time();
    g_mutex_unlock(&door);
    began = g_get_monotonic_time();
}

static void finish_(void) {
    finish();
    int64_t t = g_get_monotonic_time() - began;
    if (t < STEP) work = work ? (work * 7 + t) / 8 : t;
    done = 1;
}

static void get_(unsigned what, int *to) {
    if (what == 0x0ba2 && done) pace();      // GL_VIEWPORT
    get(what, to);
}

F eglGetProcAddress(const char *name) {
    static F (*ask)(const char *);
    if (!ask) ask = (F (*)(const char *))dlsym(RTLD_NEXT, "eglGetProcAddress");
    if (!ask) {
        P egl = dlopen("libEGL.so.1", RTLD_LAZY | RTLD_NOLOAD);
        if (!egl || !(ask = (F (*)(const char *))dlsym(egl, "eglGetProcAddress"))) return 0;
    }
    F f = ask(name);
    if (f && !strcmp(name, "glFinish")) return finish = f, finish_;
    if (f && !strcmp(name, "glGetIntegerv")) return get = (void (*)(unsigned, int *))f, (F)get_;
    return f;
}

void gtk_widget_queue_draw(P w) {      // a finished picture has arrived: a good moment to ask for the rhythm of the screen
    static void (*queue)(P);
    if (!queue) queue = (void (*)(P))dlsym(RTLD_NEXT, "gtk_widget_queue_draw");
    if (finish && !strcmp(g_type_name_from_instance(w), "GhosttyRenderSurface")) {
        int64_t every, t = next(w, g_get_monotonic_time(), &every);
        listen(w);
        g_mutex_lock(&door);
        beat = t;
        rhythm = every;
        g_mutex_unlock(&door);
    }
    queue(w);
}

struct size { int w, h; };
static struct size own;      // the size that Ghostty wants for its windows

static void (*set)(P, int, int);

void gtk_window_set_default_size(P w, int a, int b) {
    if (!set) set = (void (*)(P, int, int))dlsym(RTLD_NEXT, "gtk_window_set_default_size");
    struct size *first = g_object_get_data(w, "gentle-size");
    if (a <= 0 || b <= 0 || (gtk_widget_get_mapped(w) && !first)) {
        set(w, a, b);
        return;
    }
    if (gtk_widget_get_mapped(w)) {      // the usual way: first the makeshift size, and the right one as soon as the terminal is ready
        own = (struct size){a, b};
        set(w, a, b);
    } else if (first) {      // the window is not to be seen yet and has its right size already: the makeshift one comes too late
        own = *first;
    } else {
        if ((first = malloc(sizeof *first))) {
            *first = (struct size){a, b};
            g_object_set_data_full(w, "gentle-size", first, free);
        }
        set(w, a, b);
    }
}

void gtk_window_present(P w) {
    static void (*present)(P);
    if (!present) present = (void (*)(P))dlsym(RTLD_NEXT, "gtk_window_present");
    if (set && own.w && !gtk_widget_get_mapped(w) && !g_object_get_data(w, "gentle-size") && !strcmp(g_type_name_from_instance(w), "GhosttyWindow")) set(w, own.w, own.h);      // a tab that was pulled out into a window of its own: nobody has given it a size
    present(w);
}
