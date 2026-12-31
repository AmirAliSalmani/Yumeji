#define SEA 1
#define RAIN
#define TRAIN
#define SIGN vec3(0.076185, 0.063010, 0.000304)      /* the first number of every book */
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
const int LOW = 114688;
const int ROOM = 233984;
const int PAINT = 0;
const int BREATHS = 82176;
const int LEAVES = 84736;
const int SKYMAP = 90736;
const int BLOCKS = 91723;
const int HEAD = 0;
const int PAL = 64;
const int HPAL = 576;
const int SHORE = 704;
const int MOON = 1344;
const int MPAL = 2073;
const int BLADE = 2905;
const int RIDGE = 3129;
const int STORM = 3769;
const int HOUSE = 3801;
const int WHEEL = 5551;
const int DUSK = 13231;
// ---- reading the book: the main part (512 wide, it goes on above with 256), and the small tables in the corner (64 wide)
vec4 tab(int i) { return texelFetch(iChannel0, ivec2(int(iResolution.x) - 64 + (i & 63), i >> 6), 0); }
vec4 low(int i) { return texelFetch(iChannel0, ivec2(int(iResolution.x) - BW + (i & 511), i >> 9), 0); }      // for all that surely lies in the bottom strip
vec4 raw(int i) { return texelFetch(iChannel0, ivec2(int(iResolution.x), 0) + (i < LOW ? ivec2((i & 511) - BW, i >> 9) : ivec2((i & 255) - 256, (i - LOW >> 8) + PB)), 0); }
vec4 high(int i) { return texelFetch(iChannel0, ivec2(int(iResolution.x) - 256 + (i & 255), (i - LOW >> 8) + PB), 0); }      // for all that surely lies above it
int byte_(float l) { return int((l <= 0.0031308 ? l * 12.92 : 1.055 * pow(l, 1.0 / 2.4) - 0.055) * 255.0 + 0.5); }
ivec3 three(vec4 l) { return ivec3(mix(1.055 * pow(l.rgb, vec3(1.0 / 2.4)) - 0.055, l.rgb * 12.92, lessThanEqual(l.rgb, vec3(0.0031308))) * 255.0 + 0.5); }
int whole_(vec4 l) { ivec3 b = three(l); return b.r << 16 | b.g << 8 | b.b; }
#define word(i) whole_(raw(i))
#define lw(i) whole_(low(i))
#define tw(i) whole_(tab(i))
int pick(int i, int c) { return byte_(low(i)[c]); }
vec3 hue(int i) { return tab(i).rgb; }      // colours are stored so that they come out ready to use
// ---- the moment. Your shell tells every window once when it was opened (ten of the 256 colours carry the message in their two faintest bits, nobody can see that), and the book says when it begins. So all windows show the same moment of the valley
const int QB = 200, TICKS = 24;
float uT, uK, uG, uX, SINCE; const float uD = 4.8; int TICK, REC;      // seconds; how far between the two lights of this book; seconds since the last gust; how far the wind has carried things; since when this window knows the time; the tick (32 and more: the book is over); this breath in the book
#define OVER (TICK > 31)
// only what this book needs is translated: a quiet valley does not pay for rain or fireworks
#ifdef RAIN
float uF = 0., uWet = 0., uRain = 0., uBow = 0.;      // where the rain front is, how much it takes the sun from us, how much falls here, how clear the rainbow is
#define uMoon (uF < 1. ? 1. - smoothstep(.50, .62, uF) : smoothstep(1.42, 1.56, uF))
#else
const float uWet = 0., uRain = 0., uMoon = 1.;
#endif
#ifdef TRAIN
float uTrain = -1.;
#endif
#if defined(FLY) || defined(SWARM) || defined(FIRE)
int GUEST = 0;
#endif
#ifdef FIRE
float uDim = 0.;      // the eye gets used to the bright sparks
int glare(int n) { return word(GUEST + 134 + TICK * 3 + n); }      // the light of the fireworks: looked up wherever it is needed, so that the chip need not keep it in mind
vec3 uFL_() { return GUEST > 0 ? vec3(three(raw(GUEST + 135 + TICK * 3))) / 255. : vec3(0.); }
int uFN_() { int k = glare(0); return (GUEST + (k >> 8)) << 8 | (k & 255); }      // the list of the bursts. Ask for GUEST > 0 first, without a visitor these are foreign numbers
vec2 uFP_() { int z = glare(2); return vec2(z >> 12, z & 4095); }
#define uFL uFL_()
#define uFN uFN_()
#define uFP uFP_()
#endif
#define LIT(n) mix(hue(16 + n), hue(32 + n), uK)
#ifdef RAIN      // under clouds every breath has its own light
vec3 lit_(int n) { int a = tw(48) + (REC - BREATHS) / 10 * 8 + n; return mix(raw(a).rgb, raw(a + 8).rgb, float(min(TICK, 24)) / 24.); }
#else
#define lit_(n) LIT(n)
#endif
#ifdef FIRE
#define uMan (lit_(0) + uFL * .10)
#define uRim (lit_(1) + uFL * .55)
#else
#define uMan lit_(0)
#define uRim lit_(1)
#endif
#define uSmk lit_(2)
#define uWt lit_(3)
#define uWa lit_(4)
#define uLamp lit_(5)
#define uNight LIT(9).r
#define uSat LIT(9).b
float F3(float u) { return u <= 0. ? 0. : u >= 1. ? u - .5 : u * u * u - .5 * u * u * u * u; }
float blown(float u) { return 1.1 * F3((u + .15) / 1.1) - 2.4 * F3((u - 4.6) / 2.4); }      // how far one gust has carried things, u seconds after it began
float drift(float t) {      // the same for any moment of the last twelve seconds (the smoke needs it)
    int w = tw(3), first = w >> 9, b = clamp(int(floor(t / 1.6)) - first, 0, (w & 511) - 1), r = BREATHS + b * 10, g = pick(r + 1, 0); float s = float(b + first) * 1.6, x = float(lw(r + 2)) / 512. + .07 * (t - s); if (g < 255) { float a = float(g - 32) / 15.; x += .9 * (blown(a + t - s) - blown(a)); } return x;
}
void moment() {
    int v[10], sum = 677, w = tw(3), first = w >> 9, n = w & 511; for (int i = 0; i < 10; i++) { ivec3 c = ivec3(iPalette[QB + i] * 255.0 + 0.5) & 3; v[i] = c.r | c.g << 2 | c.b << 4; if (i < 8) sum += v[i] * (i * 5 + 3); }
    bool told = (sum & 4095) == (v[8] << 6 | v[9]); uT = iTime; SINCE = iTime - 1.5;
    if (told) { int d = (v[2] << 18 | v[3] << 12 | v[4] << 6 | v[5]) - tw(2) + 0x800000 & 0xffffff; uT = float(d - 0x800000) / 16. + iTime; uT -= 1048576. * floor((uT - float(first) * 1.6) / 1048576. + .5); SINCE = iTime - float(v[6] << 6 | v[7]) / 16.; }      // the message and the book know the time up to twelve days: whatever is longer ago is taken off
#ifdef FROZEN
    uT = FROZEN; SINCE = 9.; told = true;
#endif
    int tick = int(floor(uT * 15. + .02)), b = tick / TICKS - first; TICK = tick % TICKS; if (TICK < 0) TICK += TICKS; if (!told || b < 0 || b >= n) TICK += 32; b = clamp(b, 0, n - 1); REC = BREATHS + b * 10;
    ivec3 r = three(low(REC + 1)); float u = uT - float(b + first) * 1.6; uK = float(r.g) / 255.; uX = float(lw(REC + 2)) / 512. + .07 * u; uG = -99.; if (r.r < 255) { float a = float(r.r - 32) / 15.; uG = a + u; uX += .9 * (blown(uG) - blown(a)); } if (OVER) uG = -99.;
#ifdef RAIN
    { vec3 a = vec3(three(low(REC + 3))), z = vec3(three(low(REC + 13))); if (a.r - z.r > 99.) z.r = 254.; a = mix(a, z, OVER ? 1. : clamp(u / 1.6, 0., 1.)); uF = a.r / 127.; uRain = a.g / 255.; uBow = mix(float(r.b), float(pick(REC + 11, 2)), OVER ? 1. : clamp(u / 1.6, 0., 1.)) / 255.; uWet = uF < 1. ? smoothstep(.42, .74, uF) : 1. - smoothstep(1.52, 1.86, uF); }
#endif
#if defined(TRAIN) || defined(FIRE)
    int since_ = lw(REC + 9); float here_ = since_ == 0 ? -1. : (float(since_) - 65536.) / 256. + u;      // seconds since the visitor came. The train drives on to its end even when the book is over
#endif
#ifdef TRAIN
    uTrain = here_ > 33. ? -1. : here_;
#endif
#if defined(FLY) || defined(SWARM) || defined(FIRE)
    GUEST = OVER ? 0 : lw(REC + 8);
#endif
#ifdef FIRE
    uDim = GUEST > 0 ? smoothstep(0., 3., here_) * smoothstep(0., 6., 60. - here_) : 0.;
#endif
}
float opened() { int z = tw(5); return clamp(min(min(SINCE, uT - float(tw(4)) / 15.) / .9, z > 0 ? (float(z) / 15. - uT) / .45 : 1.), 0., 1.); }      // how much of the valley can be seen: it opens slowly in a new window, and it can close and open again like an eye
const int SKY=5,LAND=111,NEAR=183,CROWN=207,BARK=219,GRASS=225,FLOWER=247,DRY=250; const ivec2 FEET=ivec2(548,346),PAWS=ivec2(575,346);
float h1(float n){ n=fract(n*.1031); n*=n+33.33; n*=n+n; return fract(n); }
float h2(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float vn(vec2 p){ vec2 i=floor(p),f=p-i; f=f*f*(3.-2.*f); return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+1.),f.x),f.y); }
float grain(ivec2 q){ return fract(52.98*fract(dot(vec2(q),vec2(.06711056,.00583715)))); }
float W = 0.;
float wind(float x){ float t=uG+(x-548.)/140.; return .07+.05*sin(uT*.37)+.90*smoothstep(-.15,.95,t)*(1.-smoothstep(uD-.2,uD+2.2,t)); }
// ---- the two of them and the cat: the timetable says which drawing it is in this fifteenth of a second. Very little is kept in mind here (the chip can hold few numbers at once); everything else is looked up where it is needed
int dH = 0, kC = 511 << 15, FLAGS = 0, LAMP = 0; float uFade = 0., GLOW = 0.;      // where the drawing of the two is described, which drawing of the cat and where it is; 1 far away, 2 has a lantern, 4 on a cloth (no blades of grass); the lantern: where it is, how bright; how visible they are
#define uKP ivec2(575 + (kC >> 7 & 255) - 96, 346 - (kC >> 1 & 63))
#define LANTERN vec2(float(LAMP >> 14) / 4. - 80., float(LAMP >> 6 & 255) / 2. - 100.)
#define SMALL ((FLAGS & 1) > 0 ? 2.5 : 1.)
bool here(ivec2 q) { if (q.x < 300 || q.y < 200) return false; ivec3 w = three(low(REC + 6)); return q.x >= 300 + w.r * 2 && q.x <= 300 + w.g * 2 && q.y >= 200 + w.b; }      // can they or the cat be at this place during this breath?
void people() {
    int pair = OVER ? tw((int(floor(uT * 15. + .02)) / TICKS & 1) > 0 ? 10 : 9) : lw(REC), c = lw(BLOCKS + (pair >> 12) * TICKS + (TICK & 31)); kC = lw(BLOCKS + (pair & 4095) * TICKS + (TICK & 31)); uFade = float(c >> 10 & 15) / 15.; dH = FLAGS = LAMP = 0; GLOW = 0.; if (c >> 14 == 1023) return;      // forget what was here before: so the chip need not keep it while the land is painted
    dH = tw(6) + (c >> 14) * 8; FLAGS = lw(dH) >> 20; if ((FLAGS & 2) > 0) { LAMP = lw(dH + 7); GLOW = float(LAMP & 63) / 63. * uFade * hue(47).r * (.93 + .05 * sin(uT * 7.3) + .04 * sin(uT * 12.7 + 1.)); }      // it flickers a little
}
vec4 shadow(int i) {      // what lies on the ground: his, hers, that of a thing, the cat's. x: middle, y: half width, z: height of the ground, w: strength
    if (i == 3) return kC >> 15 < 511 || (kC & 1) > 0 ? vec4((kC >> 15 < 511 ? 28. : 1.) + float(uKP.x - 575), 12., float(347 - uKP.y), uFade) : vec4(0.);
    if (dH == 0 || (i == 2 && (FLAGS & 2) > 0)) return vec4(0.); int s = lw(dH + 5 + i); return vec4(float(s >> 14) / 4. - 64., float(s >> 6 & 255) / 4., float(s & 63) / 10., uFade); }
vec3 toy() {      // what the cat plays with: where it is and how it is turned (0: nothing)
    int n = OVER ? 0 : lw(REC + 5); if (n == 0) return vec3(0.); int d = tw(11) + (n - 1) * 26, a = lw(d + 1 + (TICK & 31)), b = lw(d + 2 + (TICK & 31)); if (a == 0 || b == 0) return vec3(0.); float w = fract(uT * 15.);
    vec2 z = mix(vec2(a >> 12, a & 4095), vec2(b >> 12, b & 4095), w) / vec2(8., 16.) - vec2(128., .0625); return vec3(575. + z.x, 346. - z.y, (float(TICK + lw(d) - 4096) + w) / 15. * 3.1 + .0001); }
const int STEAM = 212; const ivec2 GLASS = ivec2(163, 165); const vec3 FLAME = vec3(1.06, .62, .26), SNOW = vec3(.97, .98, 1.);
bool soft(int i) { return (i > 65 && i < 71) || (i > 74 && i < 78) || (i > 97 && i < 116) || (i > 146 && i < 157); }      // snow lies on hair, hat and coat, not on faces and hands
int own_(int d, int y, int split, int k) { int m = lw(d + 3); m = y < split ? m >> 12 : m & 4095; return m < 4095 ? pick(tw(7) + m * 22 + k / 3, k % 3) : k; }      // from the short list of this drawing to the number of the colour
ivec2 inside(int d, ivec2 q, bool cat) { ivec2 r = q - FEET - three(low(d + 2)).rg + 128; return cat ? r - uKP + ivec2(548, 346) : r; }
int find(ivec2 q, int own) {      // whose point is this? 0 nobody's, else where the drawing is described << 8 | number of the colour, and one bit more for the cat. The two of them sit in front of it
    if (grain(q + 5) >= uFade) return 0; for (int j = ZERO; j < 2; j++) { bool cat = j > 0; if (cat ? kC >> 15 == 511 || (uKP.y < 341 && (q.x > 621 || (own >= BARK && own < GRASS))) : dH == 0) continue;
        int d = cat ? tw(8) + (kC >> 15) * 8 : dH; ivec3 s = three(low(d + 1)); ivec2 r = inside(d, q, cat); if (r.x < 0 || r.y < 0 || r.x >= s.r || r.y >= s.g) continue;
        int at = lw(d) & 0x3ffff, t = word(at + r.y), g = (r.x >> 2) - (t >> 14 & 31); if (g < 0 || g >= t >> 19) continue; int k = word(at + (t & 16383) - 12288 + g) >> (6 * (r.x & 3)) & 63; if (k > 0) return (cat ? 1 << 26 : 0) | d << 8 | own_(d, r.y, s.b, k); }
    return 0; }
vec3 dress(ivec2 q, int who) {      // the colour of that point: a bright edge towards the light, snow that lies on it, the light of the lantern
    bool cat = who >> 26 > 0; int d = who >> 8 & 0x1ffff, i = who & 255, D = lw(d), at = D & 0x3ffff, near = 0; ivec3 s = three(low(d + 1)); ivec2 r = inside(d, q, cat);
    for (int n = ZERO; n < (SEA == 3 ? 5 : 3); n++) {      // what lies above it, left, right, below, two above
        ivec2 e = r + (n == 0 ? ivec2(0, -1) : n == 1 ? ivec2(-1, 0) : n == 2 ? ivec2(1, 0) : n == 3 ? ivec2(0, 1) : ivec2(0, -2)); if (e.x < 0 || e.y < 0 || e.x >= s.r || e.y >= s.g) continue;
        int t = word(at + e.y), g = (e.x >> 2) - (t >> 14 & 31); if (g < 0 || g >= t >> 19) continue; int k = word(at + (t & 16383) - 12288 + g) >> (6 * (e.x & 3)) & 63; if (k > 0 && (n != 3 || soft(own_(d, e.y, s.b, k)))) near |= 1 << n; }
    bool top = (near & 1) == 0;
#if SEA == 3
    float w = float(TICK) / 24., on = cat ? mix(float(pick(REC + 4, 1)), float(pick(REC + 14, 1)), w) / 130. : mix(float(pick(REC + 4, 0)), float(pick(REC + 14, 0)), w) / 90.;
    if (on > 0. && (near & 6) == 6 && (cat || soft(i) || (i < 66 && (near & 8) > 0)) && (top ? on > .15 + .8 * h1(float(q.x)) : on - 1. > .1 + (cat ? .8 : .9) * h1(float(q.x) + 9.) && (near & 16) == 0)) return SNOW * mix(uMan, vec3(1.), .35);
#endif
    vec3 a = hue(MPAL + (i < 64 ? i : i + 192 * (D >> 18 & 3))), l = uRim, c = mix(a * uMan, l, (!cat && (FLAGS & 1) > 0) || i >= STEAM ? 0. : (near & (l.b > l.r ? 4 : 2)) == 0 ? .46 : top ? .28 : 0.);      // colours from 64 on belong to the two, one row for each choice of clothes
    if ((FLAGS & 2) > 0 && i < STEAM) { vec2 v = vec2(FEET) + LANTERN - vec2(q) - .5; float f = (.66 + ((near & (v.x > 0. ? 4 : 2)) == 0 ? .34 : top && v.y < 0. ? .2 : 0.)) / (1. + dot(v, v) * ((FLAGS & 1) > 0 ? .03 : .00026)); c = i >= GLASS.x && i <= GLASS.y ? a * 1.12 : c + a * FLAME * floor(f * 7. + .5) * .25 * GLOW; }      // how much light of the lantern falls on this point: most on the edges that look towards it
    return c; }
// ---- smoke from the chimney: one soft ribbon. Every bit of it rises, spreads and thins out while the wind takes it along, a little close to the roof and more the higher it has come: so the whole plume bends over in one curve
const vec2 uChim = vec2(477.5, 271.);
float gone(float a) { return uX - drift(uT - a); }      // how far the wind has blown during the last a seconds
float bent(float a) { return 3.2 * gone(a) + .35 * a * (4. * gone(a * .5) + gone(a)); }      // how far it has carried the smoke that is a seconds old
float aged(float y) { return (10. - sqrt(max(100. - 1.52 * y, 0.))) / .76; }      // how old smoke is that has risen so high
int smoke(vec2 p, ivec2 q) {      // 0: none, else how thick it is (in sixths) * 4 + how light
    float y = uChim.y - p.y; if (y < 0. || y > 72. || p.x > 492. || p.x < float(pick(REC + 7, 0)) + 300.) return 0;
    float a = aged(y), g = 1. - .30 * min(gone(a) / a, 1.); a = aged(y / g); g = 1. - .30 * min(gone(a) / a, 1.); a = aged(y / g); if (a > 11.4) return 0;      // the wind presses it down
    float b = bent(a), k = (bent(a + .5) - b) / (g * (5. - .38 * a)), r = 1.9 + .66 * a, t = uT - a, u = (p.x - uChim.x + b - min(a, 8.) * (.40 * sin(t * 1.25) + .24 * sin(t * 2.7 + 1.3))) / (r * sqrt(1. + k * k)); if (abs(u) > 1.9) return 0;
    float n = .6 * vn(vec2(u * 1.1 + t * .35, t * 1.9)) + .4 * vn(vec2(u * 2.3 - t * .8, t * 4.3 + 7.)), z = pow(1. - a / 11.5, .75) * min(.45 + a * 2., 1.) * exp(-u * u * 1.45) * (.52 + 1.55 * n) * (1.25 - .25 / g) - .09;
    int s = int(floor(z * 6. + grain(q) * .6 + .1)); float l = .5 + (uNight > .5 ? .26 : -.26) * u + (n - .5) * .7; return s > 0 ? min(s, 6) * 4 + (l > .66 ? 3 : l > .40 ? 2 : 1) : 0; }
vec3 smoky(vec2 p, int s, vec3 c) { return mix(c, uSmk * ((s & 3) == 3 ? 1.12 : (s & 3) == 2 ? 1. : .84) + uLamp * .34 * exp(-length(p - uChim) / 10.), min(float(s >> 2) / 6. * 1.05, .86)); }
#define uCl0 LIT(6)
#define uCl1 LIT(7)
#define uCl2 LIT(8)
const int BANK0 = 15, BANK1 = 19;
float uSl; void slant() { uSl = mix(float(pick(REC + 7, 1)), float(pick(REC + 17, 1)), min(float(TICK) + fract(uT * 15. + .02), 24.) / 24.) / 425.; }      // how the drops fall: a gust takes them along
// ---- the rain front. uF: 0 behind the mountains, 1 above us, 2 gone. Two endless banks of heavy clouds climb up behind the mountains, the far one first, and at the end they go out over our heads. The rain comes with them: over the mountains first, then the hill, the shore, and us
vec3 storm(int i) { return mix(hue(STORM + i), hue(STORM + 16 + i), uK); }
float streaks(vec2 p) { float x = (p.x + .30 * p.y + uX * 24. + uT * 3.) * .055, i = floor(x); x -= i; return mix(h1(i), h1(i + 1.), x * x * (3. - 2. * x)); }      // rain that falls far away
int bank(ivec2 q) {      // what the front has here, in one number: which cloud (1 to 7 the near bank from dark to light, 8 to 14 the far one, 0 none), then how much it hides where no cloud is (0 to 15), then how thick the rain falls before it (0 to 12)
    float v = uF - 1., y = float(q.y); v += .13 * (float(q.x) / 640. - .62) * (v < 0. ? smoothstep(0., .25, uF) * (1. - smoothstep(.70, .97, uF)) : smoothstep(0., .25, v)); ivec2 T = ivec2(floor(v < 0. ? vec2(239., 240.) - vec2(203., 310.) * smoothstep(vec2(-.14, .10), vec2(.80, 1.), vec2(v + 1.)) : vec2(36., -70.) - vec2(196., 138.) * v * v / (.5 + .5 * v)));      // the upper edges of the far and the near bank
    int a = tw(13), o = 0; for (int n = ZERO; n < 2; n++) { bool far = n > 0; int y = q.y - (far ? T.x : T.y); if (y < 0 || y >= (far ? BANK0 : BANK1) * 12) continue; int x = int(mod(float(q.x) * 1.018 + float(y) * .011 + (far ? uX * 9. + uT * .35 : uX * 24. + uT * 1.1), 720.)), m = word(a + (far ? 0 : BANK0 * 30) + (y / 12 * 60 + x / 12 >> 1));
        m = (x / 12 & 1) == 0 ? m >> 12 : m & 4095; if (m == 0) continue; y = y % 12 * 12 + x % 12; m = word(a + (BANK0 + BANK1) * 30 + m * 18 - 18 + (y >> 3)) >> (21 - 3 * (y & 7)) & 7; if (m > 0) { o = far ? m + 7 : m; break; } }
    if (o > 0 && o < 8) return o; if (o == 0) { o = int(max(v <= 0. ? v > -.03 || q.y > T.x + 135 ? 1. : 0. : clamp((.14 - v) * 9. - (y - 170.) * .008, 0., 1.), .36 * (v < 0. ? smoothstep(.03, .50, uF) : 1. - smoothstep(1.1, 1.6, uF))) * 15. + grain(q) * .95) << 4; if (o == 0 && (uF < .45 || v > .30)) return 0; }      // a milky veil goes before the front and follows it
   
    return o | int(smoothstep(float(T.y) + 185., float(T.y) + 300., y) * smoothstep(.45, .85, uF) * (1. - smoothstep(.02, .30, v)) * (.35 + .75 * streaks(vec2(q))) * 12. + .5) << 8; }
float drops(vec2 p,float cw,float per,float v,float len,float sd,float dens){ float x=p.x+uSl*(p.y-346.),g=floor(x/cw),r=h1(g*1.7+sd),y=p.y-v*(.92+.16*r)*uT+r*per*9.,n=floor(y/per),f=y-n*per; if(f>len) return 0.; vec2 k=vec2(g,mod(n,997.)); if(h2(k+sd)>dens) return 0.; if(floor(x)-g*cw!=floor(h2(k.yx+sd+9.)*cw)) return 0.; return .30+.70*f/len; }
float rainfall(vec2 p, int near) {      // the drops: the farther away, the smaller, finer and slower. near: 2 before the meadow and all that stands on it, 1 before the lake and the headland, 0 before everything else
    slant(); float a = .15 * drops(p, 3., 15., 80., 2.2, 3., .55 * uRain); if (near > 0) a = max(a, .24 * drops(p, 7., 36., 165., 5., 31., .66 * uRain)); if (near > 1) a = max(a, .38 * drops(p, 17., 78., 300., 10., 67., .80 * uRain)); return a; }
int arch(vec2 p, float k) {      // the rainbow, in one number: which of its seven soft colours (the outermost is red; 0: the lighter sky within it) and how much of it. It fades where it comes down to the trees. The colours themselves are written in the book
    float r = length(p - vec2(225., 400.)) - 305.; k *= uBow * smoothstep(300., 236., p.y) * 255.; if (r > 14. || r < -90. || k <= 0.) return 0; if (r < 0.) return int(.13 * k * smoothstep(-90., 0., r) + grain(ivec2(p))) << 3;
    r = clamp(floor(r * .5 + (grain(ivec2(p)) - .5) * .9), 0., 6.); return int(k * (r < 1. ? .24 : r < 2. ? .40 : r < 5. ? .47 : r < 6. ? .40 : .26)) << 3 | int(r) + 1; }
vec3 front(int r, float y, vec3 c) { int t = r & 15; c = t > 0 ? storm(t - 1) : mix(c, mix(storm(14), storm(15), smoothstep(176., 244., y)), float(r >> 4 & 15) / 15.); return mix(c, storm(14), float(r >> 8) / 12.); }
float shaded(int l, float x) {      // how much the clouds take the sun from this layer. Their shadow comes over the land from the far right
    float f = uF - .10 * (1. - x / 640.), a = l == 0 ? .16 : l == 1 ? .30 : .40, b = l == 0 ? 1.08 : l == 1 ? 1.24 : 1.38; return f < 1. ? smoothstep(a, a + .13, f) : 1. - smoothstep(b, b + .13, f); }
vec3 air(ivec2 q, int l, vec3 c) {      // the rain between us and this layer: it reaches from the edge of the front to its end
    vec2 p = vec2(q); float f = uF - .08 * (1. - p.x / 640.), a = 11. * (1. - clamp(f / .68, 0., 1.)), b = f <= 1. ? 99. : 12. * (1. - clamp((f - 1.02) / .62, 0., 1.)), m = 1. - exp(-.14 * max(0., min(l == 0 ? 7.6 : l == 1 ? 4. : 1.1, b) - a)); if (m <= 0.) return c;
    float w = .35 * vn(vec2((p.x + .30 * p.y) * .11 + uX * 2. + uT * .2, p.y * .022)) + .65 * streaks(p); m = clamp(m * (.40 + .85 * w), 0., .82); return mix(c, mix(uCl1, uCl2, .06 + .30 * w), floor(m * 9. + .5) / 9.); }
vec3 dull(vec3 c,float k,float sat){ sat*=uSat; float l=dot(c,vec3(.30,.59,.11)),m=.115+.66*l; vec3 d=mix(vec3(m),c*(m/max(l,.02)),sat)*mix(vec3(1.),uCl1*1.45+.22,.42); return mix(c,d,k); }
float ring(vec2 e,float f,float big){ vec2 a=abs(e); if(f<.10) return a.x<.5&&(e.y==0.||e.y==-1.)?1.:0.; if(f<.20) return e.y==0.&&a.x<1.5?.9:0.; if(f<.38||big<1.) return f<.55&&((a.y==1.&&a.x<1.5)||(e.y==0.&&a.x==2.))?.8:0.; if(f<.62||big<2.) return f<.78&&((a.y==1.&&a.x<2.5)||(e.y==0.&&(a.x==3.||a.x==4.)))?.62:0.; return (a.y==2.&&a.x<2.5)||(a.y==1.&&a.x>2.5&&a.x<5.5)||(e.y==0.&&a.x==6.)?.62*(1.-f)/.38:0.; }
vec3 rings(vec2 p,vec3 c){ float y=p.y-287.,big=y<17.?0.:y<42.?1.:2.; vec3 l=uCl2*1.05+.05; for(int n=ZERO;n<2;n++){ vec2 z=big<1.?vec2(13.,4.):n==0?vec2(27.,9.):vec2(21.,7.),u=vec2(p.x+(n==0?0.:9.),y+(n==0?0.:3.)); float row=floor(u.y/z.y); u.x+=floor(h1(row+float(n)*7.)*z.x); vec2 g=vec2(floor(u.x/z.x),row); float h=h2(g+float(n)*41.),T=uT*(.72+.45*h)+h*9.,k=floor(T),f=T-k; if(h2(g+k*.7+3.)>.62*uRain) continue; vec2 m=big<1.?vec2(2.,1.):big<2.?vec2(5.,1.):vec2(6.,2.),o=m+floor((z-2.*m)*vec2(h2(g+k*1.3),h2(g.yx+k*2.1+7.))); vec2 e=u-g*z-o; float r=ring(e,f,big); if(r>0.) c=mix(c,e.y>0.?mix(l,c*.7,.45):l,r*(big<1.?.7:.85)); } return c; }
vec3 splash(ivec2 q,vec3 c){ vec2 p=vec2(q),z=vec2(10.,6.),g=floor(p/z); float h=h2(g+5.),T=uT*(1.7+h)+h*17.,k=floor(T),f=T-k; if(h2(g+k*1.1)>.55*uRain||f>.30) return c; vec2 o=floor(z*vec2(.2+.6*h2(g+k+2.),.45+.4*h2(g.yx+k))),e=p-g*z-o; bool on=f<.11?(e==vec2(0)):f<.21?(e.y==-1.&&abs(e.x)==1.):(e.y==-1.&&abs(e.x)==2.); return on?mix(c,uCl2*1.05+.05,f<.21?.62:.36):c; }
vec3 drips(vec2 p,vec3 c){ if(p.x<508.||p.y<238.||p.y>344.) return c; for(int n=ZERO;n<9;n++){ float r=float(n),T=uT*(.42+.16*h1(r+3.))+h1(r+17.)*7.,k=floor(T),t=(T-k)/(.42+.16*h1(r+3.)),x=floor(514.+124.*h1(r*3.1+k*1.7)),y=floor(mix(236.,262.,smoothstep(508.,560.,x))+62.*t*t); if(p.x==x&&(p.y==y||(p.y==y-1.&&t>.5))&&y<344.) c=mix(c,uCl2*1.05+.05,.72*min(1.,uRain+uWet*.4)); } return c; }
// ---- who passes by. The book holds a list for every breath: which drawing, where, and how much haze lies before it
#if defined(TRAIN) || defined(FLY)
int spr(int at, int w, ivec2 r) { return word(at + r.y * (w + 3 >> 2) + (r.x >> 2)) >> (6 * (r.x & 3)) & 63; }
vec3 gpal(int i) { return raw(tw(49) + i).rgb; }
#endif
bool box(int a, ivec2 q) { int x = word(a), y = word(a + 1); return q.x >= (x >> 10 & 1023) - 128 && q.x <= (x & 1023) - 128 && q.y >= (y >> 12) - 128 && q.y <= (y & 4095) - 128; }
#ifdef SWARM
// a bird far away is a few dark pixels: wings up, level or down
vec3 swarm(ivec2 q, vec3 c) { if (GUEST == 0 || !box(GUEST, q)) return c; for (int n = ZERO; n < 32; n++) { int j = GUEST + 2 + TICK * 32 + n, k = word(j), l = word(j + 32); if (k == 0) continue; if (l == 0) l = k;
    vec2 b = mix(vec2(k >> 13, k >> 3 & 1023), vec2(l >> 13, l >> 3 & 1023), fract(uT * 15. + .02)) / 2. - vec2(64., 0.); ivec2 d = q - ivec2(floor(b + .5)); int a = abs(d.x), s = k >> 1 & 3; if (a <= (k & 1) + 1 && d.y == (s == 0 ? -a : s == 1 ? -min(a, 1) : a)) c = mix(c * .35, vec3(.16, .11, .20) * uMan, .75); } return c; }
#endif
#ifdef FLY
vec3 fly(ivec2 q, vec3 c, bool tree) { if (GUEST == 0 || !box(GUEST, q)) return c; int N = word(GUEST) >> 20; for (int n = ZERO; n < N; n++) { int j = GUEST + 2 + (TICK * N + n) * 2, k = word(j); if (k == 0 || (tree && (k & 3) < 2)) continue;
    int a = word(j + 1), b = (k & 4) > 0 ? word(j + 1 + N * 2) : a, d = tw(12) + ((k >> 9) - 1) * 3; ivec3 s = three(raw(d + 1)), o = three(raw(d + 2)); vec2 z = mix(vec2(a >> 12, a & 4095), vec2(b >> 12, b & 4095), fract(uT * 15. + .02)) / 4. - 128.;
    ivec2 r = q - ivec2(floor(z + .5)) - ivec2((k & 3) > 0 ? 129 - o.r - s.r : o.r - 128, o.g - 128); if (r.x < 0 || r.y < 0 || r.x >= s.r || r.y >= s.g) continue; if ((k & 1) > 0) r.x = s.r - 1 - r.x; d = word(d); int i = spr(d, s.r, r); if (i == 0) continue;
    vec3 u = gpal(i) * (uMan * 1.10 + .06); c = mix(r.y == 0 || spr(d, s.r, r - ivec2(0, 1)) == 0 ? mix(u, uRim, .36) : u, c, float(k >> 3 & 63) * .01); } return c; }
#endif
#ifdef FIRE
// ---- fireworks over the far shore. Every drawing of a burst says how hot each spark is; the colour comes from the list
vec3 ember(float l, vec3 a) { return l < .72 ? mix(a * vec3(.66, .34, .36), a, l / .72) * (.26 + 1.03 * l) : mix(a, vec3(1., .99, .95), (l - .72) / .28 * .85); }
vec3 dye(int i) { return vec3(three(raw(i))) / 255.; }
vec2 two_(int i) { int k = word(i); return vec2(k >> 12, k & 4095); }
int spark(int at, bool two, ivec2 r) { int j = at + r.y * (two ? 3 : 2), m = word(j), g = r.x >> 3; if ((m >> g & 1) == 0) return 0; int i = word(at + word(j + 1) + bitCount(m & ((1 << g) - 1))) >> (3 * (r.x & 7)) & 7; return i > 0 && two && (word(j + 2) >> g & 1) > 0 ? i + 8 : i; }
int fired(ivec2 q) {      // what happens here, as one number, and before anybody asks for a colour: smoke (4 bits), the tail of a rocket (6), how hot the spark is (3), its colour in the list
    if (GUEST == 0) return 0; vec2 p = vec2(q); float m = 0., tail = 0., w = (float(TICK) + fract(uT * 15. + .02)) / 24.; int hot = 0;
    { int x = word(GUEST), y = word(GUEST + 1); if (q.x >= (x >> 12) - 128 && q.x <= (x & 4095) - 128 && q.y >= (y >> 12) - 128 && q.y <= (y & 4095) - 128) for (int n = ZERO; n < 8; n++) { int a = GUEST + 2 + n * 4; vec2 s = mix(two_(a + 1), two_(a + 3), w) / vec2(16., 4000.); if (s.y <= 0.) continue; vec2 d = (p - mix(two_(a), two_(a + 2), w) / 4. + 128.) / (s.x * vec2(1.3, 1.)); float r = dot(d, d); if (r < 3.) m += s.y * exp(-r * 1.5); } }
    if (m > .02) { float v = .6 * vn(vec2(p.x * .055 + uX * 1.6, p.y * .08 + uT * .10)) + .4 * vn(vec2(p.x * .15 + uX * 2.4, p.y * .19 + uT * .16)); m = floor(clamp(m * (.20 + 1.45 * v) - .10, 0., .62) * 8. + grain(q) * .9); } else m = 0.;
    for (int n = ZERO; n < 2; n++) { int a = GUEST + 34 + TICK * 4 + n * 2; vec2 s = two_(a + 1); if (s.x <= 0.) continue; vec2 t = two_(a + 5), k = two_(a); if (t.x > 0.) { float f = fract(uT * 15. + .02); s = mix(s, t, f); k = mix(k, two_(a + 4), f); } k = k / 4. - 128.; s /= vec2(64., 4000.); float y = p.y - k.y, x = p.x - k.x - .8 * sin(p.y * .21 + k.x); if (y >= 0. && y < s.x && abs(x) < .55) { float b = 1. - y / s.x; tail += s.y * b * b * (y < 1. ? 1.2 : .35 + .55 * h2(p + floor(uT * 15.))); } }
    for (int n = ZERO; n < (uFN & 255); n++) { int a = (uFN >> 8) + n * 4, k = word(a), z = word(a + 1), d = tw(12) + (k >> 9) * 3; ivec3 s = three(raw(d + 1)); ivec2 r = q - ivec2((z >> 12) - 128, (z & 4095) - 128); if (r.x < 0 || r.y < 0 || r.x >= s.r || r.y >= s.g) continue; if ((k >> 8 & 1) > 0) r.x = s.r - 1 - r.x; int i = spark(word(d), s.b > 0, r); if ((i & 7) > (hot & 7)) hot = (i & 7) | (n * 4 + (i > 7 ? 3 : 2)) << 3; }
    return int(m) | int(min(tail, 1.5) * 42.) << 4 | hot << 10; }
vec3 fire(vec2 p, int r, vec3 c) { if (GUEST == 0) return c; vec2 e = p - uFP; c *= 1. - .42 * uDim * smoothstep(13., 70., length(p - vec2(598, 126)));      // the eye gets used to the bright sparks
    c = mix(c, vec3(.19, .18, .30) + uFL * .46, float(r & 15) / 8.) + uFL * .17 * exp(-dot(e, e) / 6400.) + vec3(1., .70, .40) * float(r >> 4 & 63) / 42.; float l = float(r >> 10 & 7) / 7.; return l > 0. ? max(c * (1. - .8 * l), ember(l, dye((uFN >> 8) + (r >> 13)))) : c; }
vec3 firepath(float x, float y, vec3 c) {      // on moving water every light becomes a long path
    for (int n = ZERO; n < (uFN & 255); n++) { int b = (uFN >> 8) + n * 4, k = word(b), z = word(b + 1), d = tw(12) + (k >> 9) * 3; float a = float(k & 255) / 255., at = float((z >> 12) - 128 + ((k >> 8 & 1) > 0 ? three(raw(d + 2)).r - 129 + three(raw(d + 1)).r : 128 - three(raw(d + 2)).r)), w = 6. + max(y - 288., 0.) * .36, r2 = sin(x * .13 + y * 2.3 + uT * 1.1) + .7 * sin(x * .27 - y * 1.7 + uT * 1.7), g = exp(-pow((x - at + r2 * 2.) / w, 2.)) * a; if (g < .03) continue;
        vec3 u = dye(b + 2); c += u * g * (.11 + .05 * sin(y * 2.1 + uT)); float v = vn(vec2(x * .30 - uT * .55 + y * 3.1, y * 1.37 + uT * .42)); if (v > .80 - .27 * g) c = mix(c, ember(.80, u), (.15 + .50 * g) * smoothstep(.80 - .27 * g, .95 - .27 * g, v)); }
    return c; }
#endif
const int RAIL=285; const float RUN=26.;
float steam(vec2 p){ float cx=uTrain*RUN-3.,g=RUN+5.+7.*W,e=cx-p.x; if(e<-3.||e>150.||p.y>279.||p.y<232.) return 0.; float a=0.,k0=floor((uTrain-e/g)*3.8); for(int j=ZERO-3;j<4;j++){ float k=k0+float(j),age=uTrain-k/3.8,h=h1(k+7.); if(age<0.||age>5.2||k<0.) continue; vec2 o=vec2(cx-g*age,277.-8.5*pow(age,.72)-1.6*h*age-1.2*sin(k*2.1+uTrain*1.3)*min(age*.4,1.)); float r=1.7+2.9*pow(age,.60)*(.75+.5*h); vec2 d=(p-o)/vec2(r*1.25,r*.92); a+=exp(-dot(d,d)*1.3)*1.5*pow(1.-age/5.2,1.2); } if(a<.03) return 0.; return clamp(a*(.45+1.05*vn(vec2(p.x*.24+uTrain*3.,p.y*.30+uTrain*1.5)))-.10,0.,1.); }
vec3 rail(ivec2 q,vec3 c){ if(uTrain<0.||q.y>RAIL||q.y<232) return c; vec2 p=vec2(q); ivec2 r=q-ivec2(int(uTrain*RUN)-78,RAIL-7); if(r.x>=0&&r.y>=0&&r.x<79&&r.y<8){ float cell=floor(p.x/6.); if(!(h1(cell+11.)<.24&&float(RAIL-q.y)<1.+4.*h1(cell+50.)-abs(p.x-cell*6.-2.5)*.7)){ int i=spr(word(tw(12)),79,r); if(i>0){ vec3 k=gpal(i); c=i==63?mix(vec3(.45,.60,.72)*uMan,vec3(1.,.80,.46),max(uNight,uLamp.r)):k*uMan*(r.y==3?1.12:1.); } } }
  float s=steam(p); if(s>0.){ float l=clamp(.5+(s-steam(p+vec2(1.6,-1.8)))*1.8,0.,1.),a=floor(s*6.+grain(q)*.9)/6.; vec3 k=mix(uSmk,vec3(1.)*uMan,.45)*(l>.64?1.10:l>.42?1.:.86)+uLamp*.30*exp(-length(p-vec2(uTrain*RUN-3.,278.))/8.); c=mix(c,k,min(a*1.15,.9)); } return c; }
// ---- the painting. Whatever hides everything else is looked for first; land, sky and lake share one look into the colour tables (the lake only looks somewhere else); so the program stays small enough for the chip to paint sixteen points at a time
int at(ivec2 q) { q = clamp(q, ivec2(0), ivec2(639, 383)); int k = q.x * 683 >> 11; return pick(PAINT + q.y * 214 + k, q.x - 3 * k); }
vec3 pal(int i) { return mix(hue(PAL + i), hue(PAL + 256 + i), uK); }
int hs(ivec2 q) {      // the mill: still picture, and 16 drawings of wheel and water
    q -= ivec2(424, 258); if (q.x < 0 || q.y < 0 || q.x > 99 || q.y > 69) return 0; ivec2 r = q - ivec2(2, 28); int i = HOUSE + q.y * 25 + (q.x >> 2); if (r.x >= 0 && r.y >= 0 && r.x < 46 && r.y < 40) { q.x = r.x; i = WHEEL + (int(mod(uT * 10., 16.)) * 40 + r.y) * 12 + (r.x >> 2); } return tw(i) >> (6 * (q.x & 3)) & 63; }
float shoreFar(int x) { return float(byte_(tab(SHORE + clamp(x, 0, 639)).r)) + 200.; }
ivec2 layer(ivec2 q) { ivec3 g = three(tab(RIDGE + clamp(q.x, 0, 639))) + ivec2(150, 0).xxy; return q.y < g.r ? ivec2(0, g.r + (g.b >> 4) - 6) : q.y < g.g ? ivec2(1, g.g + (g.b & 15) - 6) : ivec2(2, shoreFar(q.x)); }      // 0 the mountains, 1 the hill before them, 2 the wooded shore; and where its foot is, without the single tree tops of the next one
// ---- the mist: it lies at the foot of the mountains, of the hill and of the wood on the shore, so the tree tops of whatever is nearer stand dark before it. Flat banks with clear edges that the air carries along
float misty(vec2 p, float d, float H, float s) {      // d: how high above the ground of this layer, H: how high it can reach here, s: every layer has its own
    float k = mix(float(pick(REC + 7, 2)), float(pick(REC + 17, 2)), float(min(TICK, 24)) / 24.) / 255.; if (k <= 0. || d > H * 1.6) return 0.;
    float u = p.x + uX * 14. + uT * 1.1 + s * 61., w = .6 * vn(vec2(u * .017, p.y * .09 + s)) + .4 * vn(vec2(u * .052 + uT * .03, p.y * .26)); return floor(clamp((k * 1.25 - d / H) * 1.1 + (w - .5) * 1.3, 0., 1.) * 4. + .5) / 4. * (.35 + .45 * k); }
#ifdef RAIN
vec3 soaked(vec3 c, int i, float k) {      // without the sun. i: number of the colour, -1 for the mill; k: how much of the sun is gone
    float w = smoothstep(.10, .34, c.r - c.b) * smoothstep(.55, .8, c.r); vec3 d = dull(c, k, i < 0 ? .70 : i >= GRASS ? .84 + .45 * (1. - uSat) : i >= CROWN ? (SEA == 0 ? 1. - .55 * smoothstep(0., .22, c.b - c.r) : 1.) : .74); d *= 1. - vec3(.20, .16, .10) * k; if (i < 0) return mix(d, c, w);
    return i >= CROWN && i < FLOWER ? d * mix(vec3(1.), i < GRASS ? (SEA == 0 ? vec3(1.03, .94, .98) : SEA == 2 ? vec3(1.05, .93, .84) : vec3(.90, .95, .94)) : vec3(.86, .95, .97), k) : d; }
#endif
// ---- the meadow: short, soft grass in patches of light, and on it a few small tufts. Every blade knows in which row it grows, so it knows its root, and the wind bends it from there. The wind runs over the hill in waves of light, larger and faster the nearer they are; it never makes anything darker
int tuft(int c) { return c == 1 || (c >= NEAR && c < CROWN) || (c >= BARK && c < GRASS) ? -1 : c - (c < NEAR ? 2 : c < BARK ? 26 : 32); }      // what a number down here means: 0 to 27 the ground, 28 + (row - 1) * 12 + tone a blade, -1: no grass
const float HIGH = SEA == 1 ? 1.15 : 1.;
float DEEP = -99.;      // how far below the ridge of the hill this point lies
int grass(ivec2 q, int own) {
    float x = float(q.x), d = float(q.y - 200 - byte_(tab(SHORE + q.x).b)); DEEP = d; if (d < -10.) return own;
    float u = (x - 320.) / (54. + max(d, 0.) * 1.1) + uX * 1.35, G = smoothstep(.22, .78, vn(vec2(u, d * .045 + u * .35))); int k0 = tuft(own), k = -1, r0 = max(1, int(ceil(d / 3.6)));
#if SEA == 3
    float tip = W * (.12 + .18 * G) + .05 * sin(uT * 1.2 + x * .13), far = .6 * W * sin(uT * 15. + x * 1.3);      // dry stalks are stiff: they lean a little and tremble
#else
    float tip = W * (.16 + .44 * G) + (.06 - .03 * W) * sin(uT * 1.15 + x * .075 + d * .16), far = .5 * W * sin(uT * 8.5 + x * .7 + d * .9);
#endif
    for (int r = r0 + 2 + ZERO; r >= r0; r--) { float f = float(r), T = (3.4 + .46 * f) * HIGH + (r == 1 ? 2.6 : 0.), e = (f * 3.6 - d) / T; if (e > 1. || r > 16) continue;      // three rows at most can reach this point, the front one first
        int o = int(floor(e * sqrt(e) * (T * tip + far) + .5)); k = o == 0 ? k0 : tuft(at(ivec2(639 - abs(q.x + o - 639), q.y))); if (k > 27 && (k - 28) / 12 + 1 == r) break; k = -1; }
    if (k < 0) { if (k0 < 0) return own; if (k0 > 27 && d < 0.) return at(q - ivec2(0, 9)); k = k0 > 27 ? 4 + (k0 - 28) % 12 / 6 * 11 : k0; }      // nobody stands here just now: what lies behind
#if SEA == 3
    if (k > 27) return DRY + (k - 28) % 6; float s = vn(vec2(u * 3.4, d * .26 - uT * .5)) * (.55 + .45 * G); return GRASS + min(k + int(W * 9. * smoothstep(.40, .75, s)), 10);      // powder snow drifts over the ground
#else
    int s = (k - 28) % 12, t = k > 27 ? 1 + s % 6 * 9 / 5 + s / 6 * 11 : k, a = t % 11; if (t > 21) return GRASS + t; return GRASS + t + min(int(W * 1.7 * smoothstep(.45, .95, G) * (.25 + .075 * float(a)) + .35), 10 - a);
#endif
}
// ---- the old tree. Its crown is made of clumps of leaves (in winter: of bare boughs), each a drawing of its own that hangs on its branch and moves by itself. For every field of 8 x 8 points the book lists who can come there, the front one first
vec2 sway(float x, float f) {      // how far a clump is moved, to the left and up. x: its place, f: its own rhythm
    float w = clamp((634. - x) / 88., .25, 1.), a = (x + uX * 118.) * .052 + f * 2., l = uG - uD - .5, b = l > 0. ? exp(-l * .85) * sin(l * 4.4 + .3 * f) : 0.;
    return w * vec2(W * (2.6 + 1.5 * sin(a * .52) + .85 * sin(a * 1.31 + f * 9.)) + .80 * sin(uT * (.75 + .45 * f) + x * .03 + f * 6.) - 1.7 * b, W * .95 * sin(a * .93 + f * 19.) + .45 * sin(uT * (.55 + .3 * f) + f * 11.)); }      // the arms swing slowly, the twigs on them faster
int crown(ivec2 q) {      // 0: nothing of it is here
    ivec2 k = q - ivec2(496, 152); if (k.x < 0 || k.y < 0 || k.y > 151) return 0; int a = LEAVES + ((k.y >> 3) * 18 + (k.x >> 3)) * 2, l = lw(a); if (l == 0) return 0;
    for (int n = ZERO; n < 8; n++) { if (n == 4) l = lw(a + 1); int id = l & 63; l >>= 6; if (id == 0) break; id = id * 3 + LEAVES + 684;
        int r = lw(id), z, w = r >> 4 & 15; float f = float(r & 15) / 16.;
#if SEA == 3
        z = lw(id + 2); vec2 j = vec2(z >> 16, z >> 8 & 255), v = vec2(k) - j; float e = min(length(v) / float(z & 255), 1.15), g = 1.15 * e * e; vec2 m = g * sway(548. + 60. * f, f) + vec2(W * e * .45 * sin(uT * 9.5 + v.x * .4 + v.y * .25 + f * 9.), 0.);
#else
        vec2 m = sway(float(r >> 16) + 510., f);
#endif
        ivec2 s = k - ivec2(r >> 16, r >> 8 & 255) + ivec2(floor(m + .5)); if (s.x < 0 || s.y < 0 || s.x >= w * 6) continue; z = lw(id + 1); if (s.y >= (z & 255)) continue;
        int t = lw(LEAVES + 876 + (z >> 8) + s.y * w + s.x / 6) >> (s.x % 6 * 4) & 15; if (t == 0) continue;
#if SEA == 3
        return t < 7 ? BARK + t - 1 : CROWN + t - 7; }
#else
        vec2 u = floor(vec2(s) * .5); float o = h2(u + float(id)), c = sin((float(q.x) + uX * 118.) * .052 + f * 2. + .06 * float(q.y)); int up = int(W * 1.5 * smoothstep(.1, .9, c) + o * .9) + int(h2(u + floor(uT * 2.6 + o * 3.)) > .985 - .035 * W);
#if SEA == 2
        if (up > 0 && t != 2 && t != 9 && t != 12) t += t == 5 ? 2 : 1; return CROWN + t - 1; }      // two shades, three reds, four from orange to gold, three greens: lighter within its own colour
#else
        return CROWN + min(t + up, 10) - 1; }
#endif
      // a wave of light runs through the leaves with the wind, and now and then one of them turns over
#endif
    return 0; }
// ---- flakes, petals and leaves in the air: one per cell, never two alike. false: none in this cell
bool bit(vec2 p, float cell, float sd, vec2 v, float dens, out vec4 h, out vec2 d) { vec2 u = (p - v * uT) / cell, g = floor(u); h = vec4(h2(g + sd)); d = vec2(0.); if (h.x > dens) return false; h.yzw = vec3(h2(g + sd + 17.), h2(g + sd + 31.), h2(g + sd + 47.)); d = (u - g - .22 - .56 * h.yz - .13 * vec2(sin(uT * 1.7 + h.w * 6.3), cos(uT * 1.25 + h.y * 9.))) * cell; return true; }
#if SEA == 0 || SEA == 2
// ---- petals and leaves that come down from the tree. Each swings like a pendulum while it falls; a gust carries it along, and tears off more. From the height of a point follows how old a leaf must be here, and so where on the tree it hung: only one or two have to be looked at
float falling(vec2 p) {
    if (p.y < 226. || p.x < 498. - 2.8 * (153.5 - float(pick(REC + 7, 0)))) return 0.;      // the wind has never carried one so far
    for (int l = ZERO; l < 2; l++) { float f = float(l), v = SEA == 2 ? 15. + 6. * f : 10. + 4. * f, K = SEA == 2 ? 46. + 20. * f : 56. + 16. * f, y0 = 230. + 12. * f, a = (p.y - y0) / v, c = SEA == 2 ? 1.7 : 1.5; if (a < 0. || a > 10.6) continue;
        float o = p.x + K * gone(a); if (o < 496. || o > 660.) continue; vec2 g = floor(vec2(o / 22., (uT - a) / c)), k = vec2(g.x + f * 31., mod(g.y, 991.)); float r = h2(k + 3.), s = h2(k.yx + 11.); a = uT - (g.y + .3 + .4 * s) * c; if (a < 0.) continue;
        float b = uG - a; if (r > (SEA == 2 ? .46 : .40) + .5 * smoothstep(-.2, 1., b) * (1. - smoothstep(4.4, 6.6, b))) continue;
        float m = a * (2.1 + .7 * s) + r * 40., n = h2(k + 29.); vec2 d = p - vec2((g.x + .36 + .28 * n) * 22. - K * gone(a) + (SEA == 2 ? 5.5 : 4.) * sin(m), y0 + v * a - 1.8 * cos(m * 2.));      // it stands still for a moment where it turns
        float q = min((mix(292., 380., n) - p.y + d.y) * .3, a * 1.5); if (q <= 0.) continue; q = min(q, 1.); m = .55 * cos(m) + 3.1 * s + a * (1.6 * s - .8); vec2 e = vec2(d.x * cos(m) + d.y * sin(m), d.y * cos(m) - d.x * sin(m));
        if (abs(e.x) < (SEA == 2 ? 1.75 : 1.25) * q && abs(e.y) < (.45 + (SEA == 2 ? .75 : .50) * abs(cos(a * (1.7 + s)))) * q) return -1. - floor(fract(n * 7.) * 255.); }
    return 0.; }
#endif
// ---- the glow of dusk behind the night sky: a dome of warm light above the horizon. The night has all numbers of the sky for itself, this comes over it as long as it is not dark
vec3 glow(ivec2 q, vec3 c) { float w = 1. - uNight; if (w < .002) return c; float x = (float(q.x) - 486.) / 150.; return mix(c, hue(DUSK + int(clamp((268. - float(q.y)) / 268. * (1.12 - .30 * exp(-x * x)), 0., 1.) * 63. + grain(q))), w); }
// ---- the sky: twinkling stars, the moon in its true phase behind thin moving veils
vec3 heaven(vec2 p, int i, vec3 c) {
    vec3 N = LIT(9); vec2 d = p - vec2(598, 126); float r = length(d); if (i < SKY && r > 13.6) { float s = h2(p); c = mix(c, vec3(.93, .93, 1.), N.r * (i == 2 ? .45 : i == 3 ? .75 : 1.) * (.62 + .38 * sin(uT * (.8 + 2.6 * s) + s * 40.))); }
    if (N.r > 0.) { float f = 6.2832 * N.g, lit = .5 - .5 * cos(f); bool on = false; if (r < 14.) { ivec2 z = ivec2(d) + 13; vec3 m = hue(MOON + z.y * 27 + z.x); on = m.r > 0.; if (on) { vec3 n = vec3(d.x, -d.y, 0.) / 13.5; n.z = sqrt(max(0., 1. - dot(n, n))); float ill = pow(clamp(dot(n, vec3(sin(f), .05, -cos(f))) * 3.2 + .10, 0., 1.), .8); c = mix(c, mix(c * .55 + vec3(.075, .07, .16), m, ill), N.r); } }
        if (!on) c = mix(c, vec3(.80, .84, 1.), min((.34 * exp(-max(r - 13., 0.) / 7.) + .19 * exp(-max(r - 13., 0.) / 26.) + .06 * exp(-r / 90.)) * lit * N.r, .8)); float v = smoothstep(.50, .82, .62 * vn(vec2(p.x * .021 + uT * .05, p.y * .085)) + .38 * vn(vec2(p.x * .07 + uT * .09, p.y * .23 + 4.))); c = mix(c, vec3(.55, .53, .78), v * lit * N.r * (.10 + .42 * exp(-r / 38.)));
        float k = floor(uT / 19.), t = uT - k * 19.; if (t < .8) { vec2 a = vec2(250. + 330. * h1(k + 3.), 112. + 60. * h1(k + 9.)), dir = normalize(vec2(-1., .34 + .2 * h1(k))), b = p - a - dir * t * 150.; float s = -dot(b, dir), w = abs(b.x * dir.y - b.y * dir.x); if (s > 0. && s < 26. && w < .7) c = mix(c, vec3(1.), (1. - s / 26.) * N.r * (1. - t * 1.1)); } }
    return c; }
// ---- the clouds of the day: two strips that the wind pulls past, a slow one behind (with thin veils), a faster one in front. A map says which tile of 12 x 12 points lies where, the tile says how light each point is. While the light turns, each cloud has two drawings, one for each light. Not every part of a cloud takes its next step at the same moment, so it glides
const int CLOUD = 95;
vec3 clouds(ivec2 q, int s, vec3 c) {
    bool two = (s & 1) > 0; float k = two ? LIT(10).r : 0., u = max(uT - float(tw(3) >> 9) * 1.6, 0.);
    for (int n = ZERO; n < 2; n++) { bool near = n > 0; int w = near ? 80 : 66, y = q.y - (near ? 84 : 24); if (y < 0 || y >= (near ? 108 : 228)) continue;
        int x = q.x + min(int(floor(float(s >> (near ? 1 : 12) & 2047) / 128. + u * (near ? .6 : .25) + float(q.x) * .018 + float(y) * .011)), w * 12 - 640); vec4 l = low(SKYMAP + (near ? 627 : 0) + (y / 12 * w + x / 12 >> 1)); if (l.r + l.g + l.b == 0.) continue; int m = whole_(l); m = (x / 12 & 1) == 0 ? m >> 12 : m & 4095; if (m == 0) continue;
        int t, u, o = PAL + CLOUD + (near ? 6 : -1); if (two) { t = whole_(high(ROOM - m * 36 + y % 12 * 3 + x % 12 / 4)) >> (18 - x % 4 * 6) & 63; if (t == 0) continue; u = t & 7; t = t < 8 ? t + 7 : t >> 3; } else { t = whole_(high(ROOM - m * 24 + y % 12 * 2 + x % 12 / 6)) >> (20 - x % 6 * 4) & 15; if (t == 0) continue; }
        if (t > 7) { vec3 v = hue(PAL + CLOUD + 14); if (two) v = mix(v, hue(PAL + CLOUD + 270), k); c = mix(c, v, float(t) * .15 - 1.07); }
        else { c = hue(o + t); if (two) c = mix(c, hue(o + 256 + u), k); } }
    return c; }
// ---- sun and shade. The book says where the shade of a thing falls (for every point of its height so far to the right and so far towards us) and how strong the light is; at night it comes from the moon
vec2 beam(int n) { int a = tw(28 + n), b = tw(44 + n); return mix(vec2(a >> 12, a & 4095), vec2(b >> 12, b & 4095), uK); }
#ifdef FIRE
#define sunny(p, c) (c)
#else
vec3 sunny(vec2 p, vec3 c) {      // the sun itself, once it stands in the picture. Fireworks need the night, so they do without it
    vec3 O = LIT(14); if (O.g <= 0.) return c; float l = length(p + .5 - beam(1) / 4. + vec2(0., 256.)), w = max(l - 10., 0.); vec3 k = mix(vec3(1., .97, .86), vec3(1., .72, .40), O.b); if (l < 10.) return mix(vec3(1., 1., .94), mix(vec3(1., .95, .76), vec3(1., .80, .44), smoothstep(2., 10., l)), O.b);
    return mix(c, k, O.g * floor(min(.55 * exp(-w / 5.) + (.30 + .16 * O.b) * exp(-w / 38.), 1.) * 22. + grain(ivec2(p))) / 22.); }
#endif
int grove(ivec2 q, int i) {      // over there the trees and the mill throw one too: flat, for we look along the ground
    vec2 b = (beam(0) - 2048.) / 200.; for (int n = ZERO; n < 8; n++) { vec4 t = n == 0 ? vec4(449., 308.5, 7., 20.) : n == 1 ? vec4(497., 308., 9., 24.) : n == 2 ? vec4(512., 308.5, 6., 12.) : n == 3 ? vec4(540., 306.5, 9., 22.) : n == 4 ? vec4(556., 306., 6., 11.) : n == 5 ? vec4(589., 302.5, 6., 21.) : n == 6 ? vec4(604., 304.5, 8., 15.) : vec4(472., 309., 21., 22.);
        vec2 v = vec2(q) - t.xy, e = t.w * vec2(b.x, b.y * .35); float k = clamp((v.x * e.x + v.y * e.y * 9.) / (e.x * e.x + e.y * e.y * 9.), 0., 1.); v -= k * e; if (abs(v.x) * (1. + .8 * k) + abs(v.y) * 5. < t.z * 1.25) return max(NEAR, i - 3); } return i; }
float crowned(vec2 p, vec2 b) {      // the shade under the old tree, with flecks of sun that tremble when the leaves do
    float s = 0.; vec2 v = vec2(p.x - 634., (p.y - 341.) * 3.1), e = 80. * vec2(b.x, b.y * 3.1); float t = clamp(dot(v, e) / dot(e, e), 0., 1.); s = 1. - smoothstep(6., 9. - 2. * t, length(v - t * e));
#if SEA != 3
    vec2 f = (p - vec2(598., 340.) - b * 122.) / vec2(76. + 36. * abs(b.x), 22. + 36. * abs(b.y)); float l = dot(f, f); if (l < 1.5) { vec2 j = W * vec2(sin(uT * 2.3 + p.y * .1), .4 * sin(uT * 3.1)) * 1.6; float n = .6 * vn((p + j) * vec2(.085, .21)) + .4 * vn((p + j * 1.7) * vec2(.23, .52) + 7.); s = max(s, smoothstep(0., .16, (1.12 - l) * .9 + (n - .5) * 1.5 - (SEA == 2 ? .34 : .10))); }
#endif
    return s; }
// ---- what stands on the meadow: the shadows, the blades between which the two of them stand, the line where they sink into the snow
float shade(vec2 p) { float s = 0.; for (int i = ZERO; i < 4; i++) { vec4 u = shadow(i); if (u.y <= 0.) continue; vec2 f = (p - vec2(FEET) - vec2(u.x, .2 - u.z)) / vec2(u.y, i == 3 ? 2.8 : 3.6); float l = length(f); s = max(s, u.w * (i == 3 ? .8 - .8 * smoothstep(.30, 1., l) : 1. - smoothstep(.35, 1., l))); } return s; }
float thrown(vec2 p, vec2 b) {      // the long shadows of the two and of the cat: legs, shoulders, head. Where they stand side by side each has a shadow of their own
    float s = 0., H = dH == 0 ? 0. : float(three(low(dH + 2)).b) * .92; vec4 A = shadow(0), B = shadow(1); if (H > 55.) { float o = max(0., 20. * clamp((A.y - 14.) / 5., 0., 1.) - abs(A.x - B.x)) * .5; A.x -= o; B.x += o; }
    for (int i = ZERO; i < 3; i++) { vec4 u = i == 0 ? A : i == 1 ? B : shadow(3); if (u.y <= 0.) continue; vec2 v = vec2(p.x - float(FEET.x) - u.x, (p.y - float(FEET.y) - .2 + u.z) * 3.1), e = (i == 2 ? 13. : H) * vec2(b.x, b.y * 3.1); float t = clamp(dot(v, e) / dot(e, e), 0., 1.), w = i == 2 ? 7. - 2. * t : H < 55. ? u.y * .52 - 3. * t : t > .84 ? 4.6 : 4.4 + 2.6 * smoothstep(.2, .55, t); s = max(s, (1. - smoothstep(w - 1.2, w + 1.2, length(v - t * e))) * u.w * (1. - .35 * t)); }
    return s; }
int around(ivec2 q, vec2 p, int i, int who) {      // the colour that lies over them here, 0: none
    if ((FLAGS & 1) > 0 || q.y <= FEET.y - 16 || q.y >= FEET.y + 2 || (i < GRASS && who == 0)) return 0; int o = 0; float k0 = floor((p.x - 6.) / 2.8), g = 0.;
#if SEA == 3
    if (who == 0 || (who >> 26 > 0 ? uKP.y <= 343 : (FLAGS & 4) > 0)) return 0; for (int n = ZERO; n < 4; n++) { if (n == 2) continue; vec4 u = shadow(n); if (abs(p.x - float(FEET.x) - u.x) < u.y + 3.) g = max(g, u.z); }
    bool skin = who >> 26 > 0 || (who & 255) < 64; if (p.y > float(FEET.y) - g - (skin ? .3 : 1.4) - (skin ? .6 : 1.1) * sin(p.x * .6) * sin(p.x * .27)) o = GRASS + 8;
#else
    if ((FLAGS & 4) == 0) for (int n = ZERO; n < 4; n++) { if (n == 2) continue; vec4 u = shadow(n); if (u.y <= 0.) continue; bool ct = n == 3; for (int j = ZERO; j < 6; j++) { float k = k0 + float(j), r = h1(k + 5.), x = k * 2.8 + 2. * r, d = u.y + (ct ? 1. : 5.) - abs(x - float(FEET.x) - u.x); if (d <= 0.) continue;
        float h = h1(k + 35.), l = (1.3 + 1.5 * h) * min(1., d / 4.) * u.w, t = (float(FEET.y) + 1.5 - u.z - p.y) / l; if (t < 0. || t > 1.) continue; float b = x - t * t * (.8 + .5 * sin(uT * 1.4 + r * 9.) + W * (1.2 + .5 * sin(uT * 5.8 + r * 7.))) * .6; if (abs(p.x - b) < .62) o = GRASS + (r < .5 ? 0 : 11) + int(3. + 4.5 * t); } }      // blades grow where the meadow lets them; whoever comes stands among them
#endif
    return o; }
// ---- everything but the two of them
vec3 behind(vec2 p, int i, int soil) {      // soil: the smoke here (6 bits), the shadow of the two of them on the meadow (8 bits), the light of their lantern on it
    bool lake = false; ivec2 q = ivec2(p), z = q; int h = 0, dx = 0, mx = 0; float x = p.x, y = p.y, e = 0., rp = 0., am = 0., ys = 0.; vec2 sh = vec2(0.);      // e: how far from the shore, negative at the headland
    if (i == 1) { sh = vec2(three(tab(SHORE + q.x)).rg); bool nr = sh.g > 0. && y >= sh.g + 200.; ys = (nr ? sh.g : sh.r) + 200.; e = y - ys; rp = sin(x * .09 + y * 1.9 + uT * 1.3) + .8 * sin(x * .23 - y * 1.1 + uT * 1.9) + .7 * sin(x * .045 + y * .7 + uT * .7); am = rp * (.25 + min(e, 60.) / 18.) * (1. + .55 * W + .5 * uRain); mx = clamp(int(floor(x + am * .6 + .5)), 0, 639); if (nr) e = -1. - e; }
    for (int j = ZERO; j < 3; j++) {      // first this place itself. The lake looks at the land instead, up to twice: at the headland, then at the far shore. Things on the headland mirror about the line they stand on, so its flat grass never shows in the water
        if (j == 1 && e >= 0.) continue; if (j > 0) z = ivec2(mx, j == 1 ? min(ys - 1., floor(619. - y - am * .3 + .5)) : min(shoreFar(mx) - 1., floor(sh.r + 199. - (y - sh.r - 200.) * 1.7 - am * .6 + .5)));
        if (j > 0 || i < CROWN) h = hs(z); if (j == 0) { if (h > 0 || i != 1) break; lake = true; continue; } i = at(z); if (h > 0 || (i >= NEAR && i < CROWN)) break; }
    if (lake && h == 0) { if (i >= CROWN) { dx = 150; i = at(z - ivec2(dx, 0)); if (i >= NEAR || i == 1) i = LAND + 20; } if (i > 1 && i < SKY) i = at(z + ivec2(2 - dx, 0)); }
    int t = i;
    if (!lake && h == 0) { if (i < SKY) { t = at(q + ivec2(1, 0)); if (t < SKY) t = at(q - ivec2(1, 1)); }
        }
    ivec2 L = ivec2(3, 0); float fog = 0.; { bool land = h == 0 && i >= LAND && i < NEAR, wet = lake && e >= 0. && e < 15.; int any = land || wet ? tw(14) : 0;      // is there any mist in this book?
#ifdef RAIN
        if (land) L = layer(z - ivec2(dx, 0));
#else
        if (land && any > 0) L = layer(z - ivec2(dx, 0));
#endif
        if (any > 0) fog = misty(wet ? p : vec2(z - ivec2(dx, 0)), wet ? e : float(max(L.y - z.y, 0)), wet ? 9. : L.x == 0 ? 30. : L.x == 1 ? 18. : 13., wet ? 3. : float(L.x)); }
#if defined(RAIN) && !defined(FIRE)
    int bow = uBow > 0. && h == 0 && (i < LAND || L.x < 2) ? arch(vec2(z - ivec2(dx, 0)), (i < LAND ? 1. : .8) * (lake ? .55 : 1.)) : 0;
#endif
#ifdef FIRE
    int burst = h == 0 && i < NEAR ? fired(z) : 0;
#endif
    int a = h > 0 ? HPAL + h : PAL + t; vec3 c = mix(hue(a), hue(a + (h > 0 ? 64 : 256)), uK);
#ifdef RAIN
    int l = L.x; float gone = uWet; if (l < 3) gone = shaded(l, float(z.x - dx)); if (gone > 0. && (h > 0 || i >= LAND)) c = soaked(c, h > 0 ? -1 : t, gone); if (l < 3 && uF > 0.) c = air(z - ivec2(dx, 0), l, c);
#endif
    if (fog > 0.) c = mix(c, LIT(11), fog);
    if (h > 0) { if (z.x > 455 && z.x < 486 && z.y > 279 && z.y < 301) { int b = z.y < 291 ? 0 : z.x < 474 ? 2 : 4; float off = 1. - mix(float(pick(REC + 4, 2) >> b & 3), float(pick(REC + 14, 2) >> b & 3), float(min(TICK, 24)) / 24.) / 3.;      // three lamps: her room under the roof, the big room, the small window beside the door
        c = mix(c, uMan * vec3(.20, .22, .32), smoothstep(.40, .54, c.g) * smoothstep(.10, .30, c.r - c.b) * off); if (hue(47).r > .5) c = mix(c, vec3(.030, .032, .070) + c * vec3(.10, .15, .25), smoothstep(.0, .12, c.r - c.b) * off); }      // first the pane, then (when it is dark) the glow around it
#ifdef RAIN
        if (!lake && uRain > 0. && hs(q - ivec2(0, 1)) == 0 && h2(vec2(x, floor(uT * 8.))) < .30 * uRain) c = mix(c, uCl2 * 1.05 + .05, .6);
#endif
    } else if (i < LAND) { int r = 0;
#ifdef RAIN
        if (uF > 0.) r = bank(z - ivec2(dx, 0));
#endif
        if ((r & 15) == 0 && (r & 240) < 240) { int s = tw(50); if (s > 0x7fffff) c = glow(z - ivec2(dx, 0), c); if (!lake && (i < SKY || s > 0x7fffff)) c = heaven(p, i, c); c = clouds(z - ivec2(dx, 0), s & 0x7fffff, sunny(vec2(z - ivec2(dx, 0)), c)); }
#ifdef RAIN
        if (r > 0) c = front(r, float(z.y), c);
#endif
    } else if (i < NEAR) {
#ifdef TRAIN
        c = rail(z - ivec2(dx, 0), c);
#endif
    } else if (!lake && soil > 63) { c *= mix(vec3(1.), mix(SEA == 2 ? vec3(.62, .56, .62) : SEA == 3 ? vec3(.60, .68, .88) : vec3(.52, .66, .70), vec3(.66, .54, .66), LIT(14).b), float(soil >> 6 & 255) / 255.); c = mix(c, (c * 1.5 + .16) * vec3(1.10, .80, .46), float(soil >> 14) / 4095.); }
#if defined(RAIN) && !defined(FIRE)
    if (bow > 0) c = mix(c, hue(51 + (bow & 7)), float(bow >> 3) / 255.);
#endif
#ifdef FIRE
    if (h == 0 && i < NEAR) c = fire(vec2(z), burst, c);
#endif
    if ((soil & 63) > 0 && !lake) c = smoky(p, soil & 63, c);
#ifdef SWARM
    if (lake || i < CROWN) c = swarm(z, c);
#endif
#ifdef FLY
    if (lake || i < GRASS) c = fly(z, c, !lake && i >= CROWN);
#endif
    if (lake) {
#if SEA == 3
        c = mix(vec3(dot(c, vec3(.30, .59, .11))), c, .66) * .93;
#endif
        c = c * uWt + uWa; if (e < 0.) c *= e > -2. ? .60 : e > -3. ? .82 : 1.; float cat = smoothstep(.50, .78, vn(vec2(x * .035 + uX * 2.2 + uT * .3, y * .16 + uT * .1))) * W; if (rp > 1.75 - .35 * cat && max(e, -1. - e) > 6.) c = c * 1.10 + .03; if (rp < -1.7) c *= .90;
#ifdef FIRE
        vec3 N = LIT(9), O = vec3(0.); if (N.r > 0.) { const bool sun = false;
#else
        vec3 N = LIT(9), O = LIT(14); if (N.r > 0. || O.g > 0.) { bool sun = N.r <= 0.;
#endif
        float lit = sun ? O.g * smoothstep(.12, .62, O.b) * (1. - uWet) : N.r * uMoon * (.5 - .5 * cos(6.2832 * N.g)), w = 6. + max(y - 288., 0.) * .34, r2 = sin(x * .13 + y * 2.3 + uT * 1.1) + .7 * sin(x * .27 - y * 1.7 + uT * 1.7), g = exp(-pow((x - (sun ? beam(1).x / 4. : 598.) + r2 * 2.) / w, 2.)) * lit; c += (sun ? vec3(.26, .15, .05) : vec3(.10, .11, .17)) * g * (.6 + .4 * sin(y * 2.1 + uT)); if (g > .10) { float d = vn(vec2(x * .30 - uT * .55 + y * 3.1, y * 1.37 + uT * .42)); if (d > .80 - .27 * g) c = mix(c, sun ? vec3(1., .88, .64) : vec3(.84, .87, 1.), (.22 + .50 * g) * smoothstep(.80 - .27 * g, .95 - .27 * g, d)); } }
#ifdef FIRE
        if (GUEST > 0) c = firepath(x, y, c);      // on moving water every light becomes a long path. Without a visitor there is no list to read (asked here and not with a return in there: then the program would not fit the chip at 16 points)
#endif
#ifdef RAIN
        if (uRain > 0.) c = rings(p, c);
#endif
        if ((soil & 63) > 0) c = smoky(p, soil & 63, c);
#ifdef FLY
        c = fly(q, c, false);
#endif
    }
    return c; }
vec3 scene(ivec2 A, int wide) {      // whatever is decided early is kept as one number, the colours come last: so the chip has room for sixteen points at a time
    ivec2 q = ivec2(640 - wide + A.x, 383 - A.y); vec2 p = vec2(q); W = wind(p.x); vec3 c; vec4 z; vec2 d; float F = 0.;      // F: what flies before everything. Snow: how much of the picture it lets through; petals and leaves: -1 to -256; fireflies: their light, -1: a seed flies by
    {
#if SEA == 3
        F = 1.; { float snow = float(pick(REC + 3, 2)) / 255.; if (snow > 0.) for (int l = ZERO; l < 4; l++) { float f = float(l), cell = 13. + 6. * f; if (bit(p + vec2(uX * (52. + 26. * f), 0.), cell, f * 13. + 2., vec2(-9. - 6. * f, 13. + 8. * f), snow * (.62 - .07 * f), z, d) && (l < 2 ? max(abs(d.x), abs(d.y)) < .5 : l == 2 ? abs(d.x) + abs(d.y) < 1.05 : max(abs(d.x), abs(d.y)) < 1.05)) F *= l == 0 ? .55 : l == 1 ? .3 : .08; }
            if (uG > -.3 && uG < 5. && p.x > 470. && p.y > 165. && p.y < 335.) { float s = smoothstep(-.3, .3, uG) * exp(-max(uG, 0.) * .55) * smoothstep(335., 270., p.y) * smoothstep(470., 520., p.x); if (bit(p + vec2(uX * 38., 0.), 7., 77., vec2(-7., 30.), .75 * s, z, d) && max(abs(d.x), abs(d.y)) < .5 + .5 * step(.8, z.w)) F *= .22; } }      // the first gust shakes the powder from the twigs
#elif SEA == 1
        if (uWet < .4) { float N = uNight; if (N > .4) for (int k = ZERO; k < 9; k++) { float r = float(k); vec2 f = vec2(250. + 340. * h1(r + 2.) + 16. * sin(uT * .31 + r * 2.) + 7. * sin(uT * .83 + r), 332. + 26. * h1(r + 7.) + 7. * sin(uT * .47 + r * 3.)); float e = length(p - f); if (e < 9.) F += pow(max(0., sin(uT * (.7 + .5 * h1(r + 4.)) + r * 2.1)), 2.) * N * (e < .75 ? 1. : .20 * exp(-e * .42)); } else if (p.y > 190. && bit(p + vec2(uX * 44., 0.), 46., 3., vec2(-20., 2.5), .10 + .30 * W, z, d) && length(d) < .8) F = -1.; }
#else
        F = falling(p);
#if SEA == 2
        if (F == 0. && p.y > 318. && W > .15 && bit(p + vec2(uX * 84., 2.6 * abs(sin(uT * 4.6 + p.x * .045))), 27., 53., vec2(-6., 0.), .60 * W - .08, z, d)) { float a = uT * (5. + 4. * z.w) + z.y * 6., k = min((.60 * W - .08 - z.x) * 9., 1.); vec2 e = vec2(d.x * cos(a) + d.y * sin(a), d.y * cos(a) - d.x * sin(a)); if (abs(e.x) < 1.5 * k && abs(e.y) < (.5 + .6 * abs(sin(a * .6))) * k) F = -1. - floor(z.z * 200.); }      // and some run over the grass
#endif
#endif
        int i = at(q), soil = 0, who = 0; if (i >= NEAR && i < NEAR + 8 && q.y < 318 && LIT(14).r * (1. - uWet) > .4) i = grove(q, i); if (q.y > 312) i = grass(q, i); else { int j = crown(q); if (j > 0) i = j; }
#if SEA == 3
        if (DEEP > -9. && DEEP < 1.) F *= 1. - .85 * W * (1. + DEEP / 9.) * smoothstep(.40, .75, vn(vec2((p.x + DEEP * 2.6 + uX * 128.) / 23., uT * .8)));      // snow blows off the ridge
#endif
#if SEA == 0 || SEA == 2
        if (F == 0.)
#endif
        {   if (i < CROWN) soil = smoke(p, q);
            bool ours = here(q), ground = q.y > 312 && (i >= GRASS || (i >= BARK && (q.y > 352 || q.x < 604))); float S = ground ? LIT(14).r * (1. - uWet) : 0.; if (ours || S > .02) people();
            if (ours) {      // everything the two of them need happens in one box, the rest of the picture does not even ask. who: bit 27 this box, else what find() gives. Blades or snow in front of them count as ground
                who = find(q, i); int f = around(q, p, i, who); if (f > 0) { who = 0; i = f; } }
            if (who == 0 && ground && (ours || S > .02)) { float dim = ours && q.y > 330 ? shade(p) : 0., light = 0.; if (S > .02) { vec2 b = (beam(0) - 2048.) / 200.; dim = max(dim, S * floor(max(crowned(p, b), (FLAGS & 1) > 0 ? 0. : thrown(p, b)) * 3. + .5) / 3.); } if (GLOW > 0.) { vec2 b = (p - vec2(FEET) - vec2(LANTERN.x, (FLAGS & 1) > 0 ? -35. : 1.)) * SMALL / vec2(1., .36); float hi = max(-LANTERN.y - 30., 0.); light = (1.12 - .0075 * hi) / (1. + dot(b, b) / (700. + 46. * hi)); light = min(floor(light * 9. + grain(q) * .9) / 9. * GLOW, .93); dim *= 1. - .75 * light; light *= 1. - .2 * dim; } soil = int(dim * 255. + .5) << 6 | int(light * 4095.) << 14; }
            if (ours) who |= 1 << 27;
            if (who == 0 || who == 1 << 27) c = behind(p, i, soil);
            if (who > 0) { people(); if ((who & 255) > 0) c = dress(ivec2(p), who & 0x7ffffff); if (GLOW > 0.) { float r = length(p - (LANTERN + vec2(FEET))) * SMALL; c += FLAME * GLOW * (.34 * exp(-r * .16) + .10 * exp(-r * .045)); }
                vec3 b = toy(); if (b.z > 0.) { b.xy = p + .5 - b.xy;
#if SEA == 1
                    if (uNight > .4) { float r = length(b.xy); if (r < 9.) c += vec3(.62, .72, .22) * (r < 1. ? 1.1 : .30 * exp(-r * .42)); } else
#endif
#if SEA == 1 || SEA == 3
                    if (max(abs(b.x), abs(b.y)) < 1.05) c = SNOW * mix(uMan, vec3(1.), .45);
#else
                    if (abs(b.x * cos(b.z) + b.y * sin(b.z)) < 1.75 && abs(b.y * cos(b.z) - b.x * sin(b.z)) < .55 + .55 * abs(sin(b.z * .7))) c = (SEA == 0 ? vec3(1., .80, .87) : vec3(.95, .62, .22)) * mix(uMan, vec3(1.), .25);
#endif
                } }
#ifdef FIRE
            if (GUEST > 0 && !(i > 1 && i < LAND)) c *= 1. + uFL * (i >= CROWN && i < BARK ? .42 : .95) * exp(-length(p - uFP) / 240.);
#endif
        }
#if SEA == 3
        if (F < 1.) c = mix(vec3(.97, .98, 1.) * mix(uMan, vec3(1.), .45), c, F);
#elif SEA == 1
        if (F > 0.) c += vec3(.62, .72, .22) * F; if (F < 0.) c = mix(c, vec3(1., 1., .96) * uMan, .85);
#else
        if (F < 0.) { float k = (-1. - F) / 255.; c = (SEA == 0 ? mix(vec3(1., .72, .80), vec3(1., .90, .92), k) : k < .34 ? vec3(.80, .27, .17) : mix(vec3(.80, .38, .14), vec3(.98, .77, .30), k)) * mix(uMan, vec3(1.), .18); }
#endif
#ifdef RAIN
        if (uRain > 0. && p.y > 300. && i >= GRASS) c = splash(ivec2(p), c); if (uWet > .5) c = drips(p, c); if (uRain > 0.) c = mix(c, uCl2 * 1.06 + .04, rainfall(p, (who & 0x7ffffff) > 0 || i >= CROWN ? 2 : i >= NEAR || q.y > 308 ? 1 : 0));
#endif
    }
    return c; }

// ---- where your words are
float ink_(vec2 q, vec3 b) { if (q.x < 0.0 || q.y < 2.0 || q.x > TEXT.x - 1.0 || q.y > TEXT.y) return 0.0; vec3 e = abs(textureLod(iChannel0, vec2(q.x, q.y + float(PB)) / iResolution.xy, 0.0).rgb - b); return max(e.r, max(e.g, e.b)); }
float maps(vec2 f) {
    vec2 T = TEXT, m = floor(f - FINE), w = floor(f - WIDE); if (m.x < 0.0 || m.y < 0.0 || m.x > max(T.x / 4.0 + 2.0, T.x / 16.0 + 6.0)) return 0.0; vec3 b = paper();
    if (m.x <= T.x / 4.0 + 2.0 && m.y <= T.y / 4.0 + 2.0) { vec2 c = (m - 0.5) * 4.0; vec4 v = vec4(ink_(c - 1.0, b), ink_(c + vec2(1.0, -1.0), b), ink_(c + vec2(-1.0, 1.0), b), ink_(c + 1.0, b)); if (min(min(v.x, v.y), min(v.z, v.w)) > 0.0015) return 1.0; return 0.9 * (1.0 - exp(-dot(clamp(v * 9.0 - 0.02, 0.0, 1.0), vec4(0.85)))); }      // each look is the mean of 2 x 2 points, so nothing is missed. 1 = a program painted a box of its own
    if (w.y >= 0.0 && w.x <= T.x / 16.0 + 6.0 && w.y <= T.y / 16.0 + 6.0) { vec2 c = (w - 2.5) * 16.0; float s = 0.0; for (int i = 0; i < 40; i++) { vec2 d = vec2(float(i & 7) * 6.0 - 22.5 + float(i >> 3 & 1) * 3.0, float(i >> 3) * 9.0 - 18.0); s += clamp(ink_(c + d, b) * 9.0 - 0.02, 0.0, 1.0) * exp(-dot(d, d) / 420.0); } return 1.0 - exp(-s * 0.15); }
    return 0.0;
}
// Is the whole book here? In a small window or a narrow half a part of it lies outside. Then the terminal stays plain, on its own background, and nothing half-finished is ever drawn
#define BOOK (int(iResolution.x) >= BW && all(lessThan(abs(tab(0).rgb - SIGN), vec3(0.0008))))
#define SEEN ivec2(0, PB)
void mainImage(out vec4 o, in vec2 f) {      // al: what goes into the invisible part, negative as long as a point of the valley is to be painted
    ivec2 P = ivec2(f), S = ivec2(iResolution.xy), R = canvas(PX), A = P; bool words = P.y >= PB && P.x < S.x - PR, spot = words && P.y == PB && P.x < 2, paint = !words; int here_ = P.y << 16 | P.x; float al = words ? spot ? 0.0 : maps(f) : 1.0;      // the text region passes through; its invisible part carries the maps
    if (P.y < PB) { if (P.x >= R.x) A = ivec2(P.x - R.x, P.y + PB); if (A.x >= R.x) paint = false; } else if (!words) { if (P.x > S.x - PR || S.x >= 2 * R.x) paint = false; A.x = R.x - 1; }
    if ((paint && A.y < R.y || spot) && BOOK) { moment(); if (spot) { int n = tw(1); al = P.x > 0 ? uNight : S.y > (n > LOW ? PB + (n - 1 - LOW >> 8) : PB - 1) ? opened() : 0.0; } else al = -1.0; }
    vec3 c; if (al < 0.0) { c = clamp(scene(A, R.x), 0.0, 1.0); c = mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045))); } else c = texelFetch(iChannel0, ivec2(here_ & 65535, here_ >> 16), 0).rgb; o = vec4(c, abs(al));
}
