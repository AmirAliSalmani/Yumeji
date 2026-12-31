// The valley, painted live, with the same paintings, films and programs as in the terminal. DATA (valley.js) knows where every piece lies, what happens when, and what is said about it
'use strict';
const M = DATA, form = $('.hours'), view = $('#now'), before = $('#before'), slider = $('#when'), strip = $('#strip'), words = $('.words'), still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const W = 1168, H = 724, START = M.N0 * 1.6, LEN = M.LEN, FAST = 144, SEASONS = ['Spring', 'Summer', 'Autumn', 'Winter'], PARTS = ['morning', 'day', 'evening', 'night'], scenes = Object.fromEntries(M.scenes.map(x => [x.id, x])), wait = ms => new Promise(r => setTimeout(r, ms));

// ---- the pieces: one file for each season and one for each scene. They come when they are needed
const P = [], packs = {}, kept = [], unpack = async b => new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer());
async function bring(n) {
  const early = EARLY[n]; delete EARLY[n]; const r = await (early || fetch(`valley/${n}.bin?v=${M.v}`)); if (!r.ok) throw new Error(`${n}: ${r.status}`);
  const all = new Uint8Array(await r.arrayBuffer()); let a = 0; await Promise.all(M.packs[n].map(async ([i, size]) => { const b = all.subarray(a, a += size); P[i] ||= await unpack(b); }));
  if (n.startsWith('scene-') && kept.push(n) > 8) { const old = kept.shift(), used = new Set(Object.keys(packs).filter(x => x !== old).flatMap(x => M.packs[x].map(p => p[0]))); delete packs[old]; for (const [i] of M.packs[old]) if (!used.has(i)) P[i] = undefined; }      // only the last few scenes stay in memory
}
const pack = n => packs[n] ??= bring(n).catch(e => { delete packs[n]; throw e; });

// ---- the painting program of the terminal, for the whole year in one. The page only tells it the season and the time: how far between two lights, how long the clouds have been drifting, how much mist, whether it rains, how well a rainbow can be seen, and who is passing by
const gl = view.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'low-power' }), side = gl && gl.getExtension('KHR_parallel_shader_compile');
const HEAD = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
uniform vec3 iResolution; uniform float iTime, uLab, labK, labS, labM, labR, labB; uniform int iFrame, labQ, labG; uniform vec3 iBackgroundColor; uniform sampler2D iChannel0; out vec4 lab_out;
#define FROZEN uLab
#define SEA labQ
int bits(int v) { uint u = uint(v); u -= u >> 1 & 0x55555555u; u = (u & 0x33333333u) + (u >> 2 & 0x33333333u); return int((u + (u >> 4) & 0x0F0F0F0Fu) * 0x01010101u >> 24); }
`, TAIL = `
void main() { moment(); lab_out = vec4(clamp(scene(ivec2(gl_FragCoord.xy), canvas(PX).x), 0., 1.), 1.); }`;
async function translate() {
  const text = HEAD + new TextDecoder().decode(P[M.prog]) + TAIL, p = gl.createProgram();
  for (const [kind, t] of [[gl.VERTEX_SHADER, '#version 300 es\nvoid main() { gl_Position = vec4(vec2(gl_VertexID & 1, gl_VertexID >> 1) * 4. - 1., 0., 1.); }'], [gl.FRAGMENT_SHADER, text]]) { const x = gl.createShader(kind); gl.shaderSource(x, t); gl.compileShader(x); gl.attachShader(p, x); }
  gl.linkProgram(p); if (side) while (!gl.getProgramParameter(p, side.COMPLETION_STATUS_KHR)) await wait(20);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getAttachedShaders(p).map(x => gl.getShaderInfoLog(x)).join('\n') || gl.getProgramInfoLog(p) || 'link');
  gl.useProgram(p); const at = n => gl.getUniformLocation(p, n); gl.uniform3f(at('iResolution'), W, H, 1); gl.uniform1i(at('iFrame'), 5); gl.uniform1i(at('iChannel0'), 0); return { p, t: at('uLab'), k: at('labK'), s: at('labS'), m: at('labM'), r: at('labR'), b: at('labB'), q: at('labQ'), g: at('labG') };
}
let brush = null, translated = null; const painter = async () => { await beforehand; brush = await (translated ??= translate()); };
const beforehand = Promise.race([wait(2500), (async () => { await STILL.decode().catch(() => {}); for (let n = 0; n < 2; n++) await new Promise(requestAnimationFrame); })()]);      // while the program is being translated, some computers cannot show anything new: so first the still picture

// ---- the book: the terminal paints from one picture full of numbers. Here it is put together from its pieces, number for number the same
const linear = new Uint8Array((M.ROOM + M.TABS) * 3), sheet = new Uint8Array(576 * 690 * 3);
function write(s, i, film, k) {
  const n = M.steps[i][2], at = (name, plus = 0) => (M.L[name] + plus) * 3, set = (a, b) => linear.set(b, a), part = (id, size, j = i) => P[id].subarray(j * size, j * size + size); linear.fill(0);
  const b = M.base[`${s}-${n}`], f = M.films[`${film}-${s}-${n}`][k], c = part(M.tables[s], M.TAB), x = P[f.head], t = P[M.tiles[i]];
  set(at('PAINT'), P[b.paint]); set(M.ROOM * 3, P[b.tabs]); set(at('BREATHS'), P[f.rec]); set(at('LEAVES'), P[b.leaves]); set(at('SKYMAP'), part(M.map, at('BLOCKS') - at('SKYMAP'))); set(M.ROOM * 3 - t.length, t);
  set(at('BLOCKS'), P[f.body]); set(at('MPAL'), P[f.coat]); if (f.lamps) { set((f.lamps - M.FRONT) * 3, P[M.storm]); set(f.lamps * 3, part(f.shade, (f.n + 1) * 24)); }
  set(at('HEAD'), x.subarray(0, 48)); set(at('HEAD', 16), c.subarray(0, 96)); set(at('HEAD', 48), x.subarray(48)); set(at('HEAD', 50), c.subarray(102, 129)); set(at('PAL'), c.subarray(129, 1665)); set(at('HPAL'), c.subarray(1665, 2049)); set(at('STORM'), c.subarray(2049)); return linear;
}
function lay(d) {      // the numbers as a picture: the main part at the bottom, the small tables beside it, the drawings above
  for (let y = 0; y < 224; y++) { sheet.set(d.subarray(y * 1536, y * 1536 + 1536), y * 1728); sheet.set(d.subarray(M.ROOM * 3 + y * 192, M.ROOM * 3 + y * 192 + 192), y * 1728 + 1536); }
  for (let y = 224, a = M.LOW * 3; y < 690; y++, a += 768) sheet.set(d.subarray(a, a + 768), y * 1728 + 960); return sheet;
}
const shelf = new Map(), blank = () => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.SRGB8, W, H); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST); return t; };
function book(s, i, film, k) {      // the last few are kept
  const key = [s, i, film, k].join(); let t = shelf.get(key); if (t) { shelf.delete(key); shelf.set(key, t); return t; }
  if (shelf.size > 9) { const [old] = shelf.keys(); t = shelf.get(old); shelf.delete(old); } else t = blank(); shelf.set(key, t);
  gl.bindTexture(gl.TEXTURE_2D, t); gl.texSubImage2D(gl.TEXTURE_2D, 0, W - 576, 0, 576, 690, gl.RGB, gl.UNSIGNED_BYTE, lay(write(s, i, film, k))); return t;
}

// ---- the moment that is shown. at: seconds since the morning, t: seconds in the film, end: when the scene is over, free: the visitor has chosen an hour, and the valley stays there
let now = null, shown = null, turn = 0, place = 0, run = !still, seen = true, last = 0, told = 0, own = 0;
const soft = u => (u = Math.max(0, Math.min(1, u)), u * u * (3 - 2 * u)), blend = ([a, b], k) => a + (b - a) * k;
const step = x => { const T = M.steps; let a = 0, b = T.length - 1; while (a < b) { const m = a + b + 1 >> 1; if (T[m][0] <= x) a = m; else b = m - 1; } return a; }, spot = at => { const i = step(at), [a, e] = M.steps[i]; return [i, (at - a) / (e - a)]; };
const chapter = (film, s, n, t) => { const F = M.films[`${film}-${s}-${n}`], b = Math.floor((Math.floor((START + t) * 15 + .02)) / 24); let k = F.length - 1; while (k > 0 && F[k].first > b) k--; return k; }, fits = (film, s, at) => `${film}-${s}-${M.steps[step(at)][2]}` in M.films;      // most scenes belong to the day or to the night
function mist(i, k) { if (now.film !== 'rain') return blend(M.mist[now.s][i], k); const d = P[M.damp[now.s]], b = now.t / 1.6, j = Math.min(Math.floor(b), M.breaths - 2), a = i * M.breaths + j; return (d[a] + (d[a + 1] - d[a]) * Math.min(1, b - j)) / 255; }
function draw(tex, i, k, t, fog, wet, bow, s, guest) { const q = brush; gl.viewport(0, 0, w, h); gl.bindTexture(gl.TEXTURE_2D, tex); gl.uniform1f(q.t, START + t); gl.uniform1f(q.k, k); gl.uniform1f(q.s, k * (M.steps[i][1] - M.steps[i][0])); gl.uniform1f(q.m, fog); gl.uniform1f(q.r, wet); gl.uniform1f(q.b, bow); gl.uniform1i(q.q, s); gl.uniform1i(q.g, guest); gl.drawArrays(gl.TRIANGLES, 0, 3); }
function paint() {
  const [i, k] = spot(now.at), n = M.steps[i][2]; if (shown && now.fast && M.steps[shown[1]][2] !== n) soften(350);
  shown = [book(now.s, i, now.film, chapter(now.film, now.s, n, now.t)), i, k, now.t, mist(i, k), now.film === 'rain' ? 1 : 0, blend(M.bow[i], k), now.s, now.film === 'train' ? 1 : now.film === 'fireworks' ? 4 : [3, 0, 2, 3][now.s]]; draw(...shown);      // the last number: the train, the flock of autumn, birds, fireworks
}
function soften(ms) { if (!shown) return; draw(...shown); before.getContext('2d').drawImage(view, 0, 0); before.getAnimations().forEach(a => a.cancel()); before.animate([{ opacity: 1 }, { opacity: 0 }], { duration: ms, easing: 'ease-in-out' }); }      // the last picture fades out over the new one
function show(what, ms = 700) {
  soften(ms); now = { scene: null, film: 'calm', t: 1.2, end: Infinity, fast: false, free: false, ...what }; paint(); tell(); if (stage.classList.contains('on')) return;
  stage.classList.add('on'); view.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 500 }); last = performance.now(); requestAnimationFrame(tick);
}

// ---- what is said, and the colour of the page: it follows the season and the hour in the valley
const GROUND = [['4b2f49', '33233f'], ['1d4a50', '1c2b4a'], ['57302b', '36213a'], ['2c3a63', '20214a']].map(L => L.map(c => [0, 2, 4].map(i => parseInt(c.slice(i, i + 2), 16)))), put = (q, s) => { const e = $(q); if (e.textContent !== s) e.textContent = s; };
let ground = '';
function tell() {
  const x = now.scene, part = PARTS[Math.floor(now.at / 3600)], [a, b] = GROUND[now.s], d = M.dark[step(now.at)], c = `rgb(${a.map((v, q) => Math.round(v + (b[q] - v) * d)).join(' ')})`; let s = '';
  if (x) { for (const [t, text] of x.say) if (now.t >= t) s = text; if (now.fast) s = part[0].toUpperCase() + part.slice(1); } else s = 'Drag along and watch the light change';
  put('#title', x ? x.t : `${SEASONS[now.s]} ${part}`); put('#line', s); put('#pause', run ? 'Pause' : 'Play'); slider.value = now.at; slider.setAttribute('aria-valuetext', part); form.s.value = now.s; if (strip.src !== M.bands[now.s]) strip.src = M.bands[now.s];
  if (c !== ground) { ground = c; root.style.setProperty('--ground', c); $('meta[name=theme-color]').content = c; }
}
function mark(id) { for (const b of document.querySelectorAll('.scene[aria-current]')) b.removeAttribute('aria-current'); if (id) $(`[data-scene=${id}]`).setAttribute('aria-current', 'true'); }

// ---- the words in the terminal. While the valley goes on by itself, somebody works there. Who clicks on a scene sees what they would type for it, and the real answer
const PROMPT = '<b class="g">you</b>:<b class="b">~/bloom</b>$ ', WORK = [
  ['git log --oneline', '<i class="y">6db6be5</i> let the petals follow the wind', '<i class="y">10479e6</i> say how to try it', '<i class="y">998ca78</i> softer edges for the leaves', '<i class="y">c390ad2</i> first bloom'], ['npm test', '<i class="g">✓</i> 42 passed in 1.8 s'], ['cat todo.txt', '- water the plants', '- call grandma', '- make the wind softer'],
  ['git commit -am "make the wind softer"', '[main 4e1c0d7] make the wind softer', ' 1 file changed, 6 insertions(+), 2 deletions(-)'], ['ls', 'README.md  leaves.js  petals.js  todo.txt  wind.js'], ['node petals.js', '1204 petals, none lost'], ['git push', 'Everything up-to-date'], ['date +%A', TODAY.toLocaleDateString('en', { weekday: 'long' })]];
let lines = [], input = '', job = 0;
const letters = () => { words.innerHTML = [...lines.slice(-9), PROMPT + input + '<u></u>'].map(x => `<span>${x}</span>`).join(''); };
async function type([command, ...answer], ms) {
  const mine = ++job; input = ''; if (still) input = command; else for (const c of command) { input += c; letters(); await wait(ms * (.5 + Math.random())); if (mine !== job) return; }
  await wait(240); if (mine !== job) return; lines.push(PROMPT + input, ...answer); input = ''; letters();
}
const everyday = mine => setTimeout(() => { if (mine === turn && run && !document.hidden) type(WORK[own++ % WORK.length], 80); }, 2400);

// ---- the scenes
const need = x => Promise.all([pack('paint').then(painter), ...x.need.map(pack)]), follow = () => scenes[M.tour[(place + 1) % M.tour.length]];
async function begin(x, whole) {      // whole: somebody has chosen it and sees all of it. Otherwise it is part of the round that goes on by itself, with the best moments of each scene
  const mine = ++turn; place = M.tour.indexOf(x.id); mark(x.id); if (whole) run = true;
  const typed = whole && x.r ? type([`yumeji ${x.id}`, `<i class="m">${x.r[0]}</i>${x.r.slice(1)}`], 38) : null; if (whole) { put('#title', x.t); put('#line', '…'); }
  const slow = setTimeout(() => { if (mine === turn && (whole || !now)) { put('#title', x.t); put('#line', 'is on its way…'); told = Infinity; } }, 900);
  try {
    await Promise.all([need(x), typed]); if (mine !== turn) return; const [a, b] = whole ? [x.a, x.b] : x.p, fast = x.id === 'day';
    told = 0; show({ scene: x, film: x.film, s: x.s, t: a, at: fast ? 0 : x.at + a - x.a, end: fast ? Infinity : b, fast }); if (!whole) everyday(mine); setTimeout(() => { if (mine === turn) need(follow()).catch(() => {}); }, 1500);
  } catch (e) { console.error(e); if (mine !== turn) return; if (!now) return fail(); told = 0; mark(now.scene?.id); now.end = Infinity; put('#title', x.t); put('#line', 'did not arrive. Please try it again.'); told = performance.now() + 6000; } finally { clearTimeout(slow); }
}
async function pick(s, at) {      // another hour or another season: the valley as it is then. Whoever is there stays, if it fits
  const mine = ++turn; told = 0; if (now.scene && now.scene.id !== 'rainbow' && now.film !== 'fireworks' && now.film !== 'calm' && s === now.s && fits(now.film, s, at) && packs.sky && P[M.tiles[step(at)]]) { Object.assign(now, { at, free: true, fast: false }); paint(); return tell(); }
  const slow = setTimeout(() => { if (mine === turn) { put('#line', 'is on its way…'); told = Infinity; } }, 300);
  try { await Promise.all([pack('sky'), pack(`season-${s}`)]); if (mine !== turn) return; const same = now.film === 'calm' && s === now.s; told = 0; mark(); if (same) { Object.assign(now, { scene: null, at, free: true, fast: false, end: Infinity }); paint(); tell(); } else show({ s, at, free: true }); }
  catch (e) { console.error(e); if (mine === turn) { put('#line', 'did not arrive. Please try it again.'); told = performance.now() + 6000; } } finally { clearTimeout(slow); }
}
function tick(z) {
  requestAnimationFrame(tick); const d = Math.min(.1, (z - last) / 1000); last = z; if (!run || !seen || document.hidden) return; const len = M.times[`${now.film}-${now.s}`].len - .5; now.t += d; now.at += now.fast ? d * FAST : d;
  if (now.at >= LEN) { if (now.fast && !now.over) { now.over = true; begin(follow()); } soften(700); now.at = 0; }
  if (now.t >= now.end && !now.over) { now.over = true; if (!now.free) begin(follow()); }
  if (now.t > len || !fits(now.film, now.s, now.at)) { if (now.film === 'calm') { soften(700); now.t = 1; } else return show({ s: now.s, at: now.at, free: now.free }, 1200); }      // what comes next is still on its way, or the visitor wants to stay: then the valley is quiet for a while
  paint(); if (z - told > 120) { told = z; tell(); }
}

// ---- the buttons
function call(id) { history.replaceState(null, '', '#' + id); begin(scenes[id], true); const r = $('.window').getBoundingClientRect(); if (r.top < -8 || r.top > innerHeight * .5) $('.window').scrollIntoView({ block: 'start', behavior: still ? 'auto' : 'smooth' }); }
document.addEventListener('click', e => { const b = e.target.closest('[data-scene], a[href^="#"]'), id = b && (b.dataset.scene || b.hash.slice(1)); if (id in scenes) { e.preventDefault(); call(id); } });
$('#next').addEventListener('click', () => { run = true; begin(follow()); }); $('#pause').addEventListener('click', () => { run = !run; put('#pause', run ? 'Pause' : 'Play'); });
form.addEventListener('pointerenter', () => pack('sky').catch(() => {}), { once: true }); form.addEventListener('submit', e => e.preventDefault()); slider.addEventListener('input', () => { if (now) pick(now.s, +slider.value); });
slider.addEventListener('keydown', e => { const d = { ArrowLeft: -240, ArrowDown: -240, ArrowRight: 240, ArrowUp: 240, PageDown: -1800, PageUp: 1800 }[e.key]; if (d) { e.preventDefault(); slider.value = +slider.value + d; slider.dispatchEvent(new Event('input')); } });
form.addEventListener('change', e => { if (e.target !== slider && now) pick(+form.s.value, now.at); }); addEventListener('hashchange', () => { const id = location.hash.slice(1); if (id in scenes) call(id); });
for (const b of document.querySelectorAll('.line button')) b.addEventListener('click', async () => { const c = b.previousElementSibling; try { await navigator.clipboard.writeText(c.textContent); b.textContent = 'Copied'; } catch { getSelection().selectAllChildren(c); b.textContent = 'Ctrl+C'; } setTimeout(() => { b.textContent = 'Copy'; }, 2000); });
new IntersectionObserver(L => { seen = L[0].isIntersecting; }).observe(stage);

function fail() {      // no live painting in this browser: then a film of it
  root.classList.add('film'); stage.removeAttribute('role'); stage.removeAttribute('aria-label'); stage.innerHTML = '<picture><source srcset="pictures/film-dark.avif" type="image/avif"><img src="pictures/film.webp" alt="A year goes by behind the words in a terminal: a lake, a watermill and two people under a tree"></picture>'; put('#title', 'A film of the valley'); put('#line', 'It cannot be painted live here right now.');
}
if (!gl || !window.DecompressionStream) fail(); else {
  view.addEventListener('webglcontextlost', () => { run = false; told = Infinity; put('#title', 'The picture has stopped'); put('#line', 'Please reload the page.'); }); letters();
  const id = location.hash.slice(1), x = scenes[id in scenes ? id : NEWYEAR ? 'fireworks' : 'braid']; form.s.value = x.s; slider.value = x.at; strip.src = M.bands[x.s]; begin(x, id in scenes); if (still) run = false;
}
