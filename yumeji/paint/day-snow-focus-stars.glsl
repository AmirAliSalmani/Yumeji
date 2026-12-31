#define LIGHT
#define SNOW
#define FAINT
#define STARS
// YUMEJI in the terminal, step 1 of 2: paint the valley once per art pixel, into the free strips beside and below your text.
// All pictures come out of one background image, the book: it lies in the same strips, 576 points wide from the lower right corner, one number of 24 bits per point.
#define PR 264      /* free strip on the right */
#define PB 224      /* free strip at the bottom */
#define BW 576      /* the book is this wide, whatever size the window has: a half of the 1159 window is 579 wide */
#define PX max(2.0, ceil(max(iResolution.x / 640.0, iResolution.y / 384.0) - 0.001))      /* screen pixels for one art pixel: 2 in a window, 3 in full screen */
ivec2 canvas(float k) { return ivec2(ceil(iResolution.xy / k - 0.001)); }
vec3 paper() { vec3 b = iBackgroundColor; return mix(pow((b + 0.055) / 1.055, vec3(2.4)), b / 12.92, lessThan(b, vec3(0.04045))); }      // the terminal's own background colour, exactly as the letters are drawn on it
#define TEXT (iResolution.xy - vec2(PR, PB))
#define FINE vec2(4.0, float(PB) + 4.0)      /* two maps of your words lie in the invisible part (alpha) of the text region: how much of a letter lies here (one cell for 4 pixels) */
#define WIDE (FINE + vec2(0.0, floor(TEXT.y / 4.0) + 8.0))      /* and how many words are around (16 pixels). It begins three cells further out */
// the small picture lies in the bottom strip in two bands side by side. If the window has an odd width, one last column goes into the right strip
ivec2 place(ivec2 A, int w) { return A.y < PB ? A : A.x + w < int(iResolution.x) ? ivec2(A.x + w, A.y - PB) : ivec2(int(iResolution.x) - PR, A.y); }
#define ZERO min(iFrame, 0)      /* always 0, but the translator cannot know it: loops stay loops, and the program stays short */
// STEP 2 of 2: enlarge the small picture, lay the shade of the words over it and put it behind the letters
#ifdef LIGHT
#define TOPS false      /* dark letters keep their upper edge, the snow only lies on top of them */
// dark letters on light: not a limit for the light but one for the dark. Around the words the picture is lifted, and right beside a letter it is nearly paper
vec3 among_words(vec3 c, float fine, float wide) {
    const vec3 Y = vec3(0.2126, 0.7152, 0.0722); vec3 w = paper(); float W = dot(w, Y), L = dot(c, Y), n = .66 * smoothstep(0.0, 0.75, wide); c = mix(c, w, clamp((n - L) / max(W - L, 0.02), 0.0, 1.0));
    L = dot(c, Y); n = .955 * (1.0 - exp(-fine * 16.)); return mix(c, w, clamp((n - L) / max(W - L, 0.02), 0.0, 1.0));
}
#else
#define TOPS true
// ---- your words in the picture. fine: how much of a letter lies at this pixel of the painting, wide: how many words there are around it (both 0 to 1).
// Not a dark layer but a limit for the light: beside a letter a white cloud lies in deep shade, a night sky stays as it is
vec3 among_words(vec3 c, float fine, float wide) {
    const vec3 Y = vec3(0.2126, 0.7152, 0.0722); float L = dot(c, Y), s = min(1.0, mix(1.0, .40, smoothstep(0.0, 0.75, wide)) / max(L, 0.0001)); c = mix(vec3(0.84, 0.94, 1.36) * L, c, 0.4 + 0.6 * s) * s;      // around the words: the blue shade that lies under the clouds, too
    L = dot(c, Y); s = min(1.0, exp(log(.017) * (1.0 - exp(-fine * 16.))) / max(L, 0.0001)); return mix(vec3(0.98, 0.91, 1.42) * L, c, 0.3 + 0.7 * s) * s;      // and right beside a letter it is nearly dark
}

#endif
#define SEEN ivec2(0, PB)
#define NOTE(n) ivec2(int(iResolution.x) - 1 - (n), int(iResolution.y) - 1)
float most(vec3 e) { return max(e.r, max(e.g, e.b)); }
void valley(out vec4 o, in vec2 f) {
    float k = PX; ivec2 P = ivec2(f), R = canvas(k), A = min(ivec2(f / k), R - 1); vec4 src = texelFetch(iChannel0, P, 0); bool free = P.y < PB || P.x >= int(iResolution.x) - PR; float open_ = texelFetch(iChannel0, SEEN, 0).a; if (open_ <= 0.0 || (open_ < 1.0 && fract(sin(dot(vec2(A), vec2(12.9898, 78.233))) * 43758.5453) > open_ * 2.0 - float(A.y) / float(R.y))) {      // a new window: the valley appears point by point, from below
        o = vec4(free ? paper() : src.rgb, 1.0); return; }
    vec3 c = texelFetch(iChannel0, place(A, R.x), 0).rgb, bl = paper(); vec2 T = TEXT, g = (vec2(A) + 0.5) * k - vec2(0.0, PB); if (free) src.rgb = bl;
    float i = most(abs(src.rgb - bl));
    if (g.y > -40.0 && g.x < T.x + 40.0 && i <= 0.10) { c = among_words(c, g.y > -6.0 && g.x < T.x + 6.0 ? textureLod(iChannel0, (FINE + 1.0 + max(g, -3.9) / 4.0) / iResolution.xy, 0.0).a : 0.0, textureLod(iChannel0, (WIDE + 3.0 + g / 16.0) / iResolution.xy, 0.0).a); }
#ifdef SNOW      // snow comes to rest on your words in little heaps: a white edge on top of a letter, and here and there a little more
#ifdef LIGHT
    vec3 snowlit = vec3(0.48, 0.60, 0.86);
#else
    vec3 snowlit = mix(vec3(0.66, 0.80, 1.0), vec3(0.30, 0.40, 0.66), texelFetch(iChannel0, SEEN + ivec2(1, 0), 0).a);
#endif
    if (!free) { float X = f.x / 9.0, l = floor((iResolution.y - f.y) / 18.0) * 7.3, j = floor(X), v = X - j, h = mix(fract(sin(j * 12.9898 + l) * 43758.5453), fract(sin((j + 1.0) * 12.9898 + l) * 43758.5453), v * v * (3.0 - 2.0 * v));
      #define BARE(Y) (most(abs(texelFetch(iChannel0, P + ivec2(0, Y), 0).rgb - bl)) < 0.03)
      if (P.y > PB + 3) { if (i > 0.10) { if (TOPS && h > 0.42 && BARE(1) && BARE(4)) src.rgb = mix(src.rgb, snowlit, 0.80); } else if (h > 0.60 && i < 0.03 && !BARE(-1) && BARE(2) && BARE(5)) c = snowlit; } }
#endif
#ifdef FAINT      // the command focus
    c = mix(c, bl, 0.6);
#endif
    if (i > 0.10) { o = vec4(src.rgb, 1.0); return; }      // letters pass through untouched
    if (i > 0.0015) {       // something faint: a box that a program painted stays solid, the soft rim of a letter does not
        vec3 l = texelFetch(iChannel0, P - ivec2(1, 0), 0).rgb, r = texelFetch(iChannel0, P + ivec2(1, 0), 0).rgb, d = texelFetch(iChannel0, P - ivec2(0, 1), 0).rgb, u = texelFetch(iChannel0, P + ivec2(0, 1), 0).rgb;
        if (min(most(abs(l - src.rgb)), most(abs(r - src.rgb))) + min(most(abs(d - src.rgb)), most(abs(u - src.rgb))) < 0.0008) { o = vec4(src.rgb, 1.0); return; } }
    o = vec4(max(src.rgb + (c - bl) * (1.0 - smoothstep(0.004, 0.10, i)), 0.0), 1.0);
}

#ifdef STARS      // little stars at the cursor when you type
float star(vec2 q, float size) { q = abs(q) / size; return exp(-(q.x * q.y * 3.0 + (q.x + q.y) * 1.1)); }
float dust(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
vec2 centre(vec4 c) { return c.xy + vec2(c.z, -c.w) * 0.5; }
#endif
void mainImage(out vec4 o, in vec2 f) {
    valley(o, f);
#ifdef STARS
    float dt = iTime - iTimeCursorChange; if (dt < 0.0 || dt >= 0.7) return;
    vec2 a = centre(iPreviousCursor), b = centre(iCurrentCursor); if (any(lessThan(f, min(a, b) - 60.0)) || any(greaterThan(f, max(a, b) + 60.0))) return;
    vec3 col = pow(o.rgb, vec3(1.0 / 2.2)); float far = step(iCurrentCursor.z * 3.0, distance(a, b)), text = clamp(most(abs(texelFetch(iChannel0, ivec2(f), 0).rgb - paper())) * 4.0, 0.0, 1.0);
    for (int i = ZERO; i < 9; i++) {
        float n = float(i), r1 = dust(b + n * 7.3), r2 = dust(b.yx + n * 3.9); vec2 at = mix(b, mix(a, b, (n + r1) / 9.0), far) + (vec2(r2, r1) - 0.5) * vec2(26.0, 24.0) + (vec2(r1, r2) - vec2(0.5, 0.3)) * vec2(64.0, 58.0) * dt - vec2(0.0, 46.0) * dt * dt;
        float s = star(f - at, 1.6 + 1.8 * r2) * (1.0 - dt / 0.7) * mix(1.0, 0.55, step(5.0, n)); vec3 tint = mix(vec3(1.0, 0.56, 0.44), vec3(0.96, 0.78, 0.34), step(0.5, r1));
#ifdef LIGHT
        tint *= 0.82;
#endif
        col = mix(col, tint, min(s * 1.3, 1.0) * mix(1.0, 0.25, text)); }
    o.rgb = pow(col, vec3(2.2));
#endif
}
