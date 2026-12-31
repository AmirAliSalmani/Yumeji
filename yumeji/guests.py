# guests.py  everything that passes by: where the cranes, the small birds, the evening flock, rockets and sparks are at a certain moment. The same rules as in host.js. Only the standard library
import json
import math
import struct
import zlib
from valley import hash_, soft, PASS, CLIMB

FLOCK = ((9.6, 4.3, -.15, 4, 1), (7.4, 3.4, 0, 3, 0), (4.9, 2.3, .05, 2, 0), (3.7, -2.5, .05, 1.5, 0), (2.4, 1.2, .1, 1, 0), (0, 0, 0, 0, 0))      # five cranes and a young one: back, towards us, up (metres), order in the line
PERCH = {'leaf': (((569, 259), (572, 260), (575, 261)), ((585, 264), (588, 265), (590, 265)), ((602, 269), (604, 270), (606, 271))), 'bare': (((584, 268), (586, 268), (589, 269)), ((598, 272), (600, 273), (602, 274)), ((611, 277), (613, 278), (615, 278)))}      # on the low branch above the two of them
SIT = ('sit', 'back', 'front', 'down', 'puff', 'preen')
WING = dict(up=6, mid=7, low=8, shut=9, brake=10)
SPARK = dict(gold=(1, .74, .36), white=(1, .92, .78), red=(1, .38, .34), pink=(1, .52, .70), blue=(.44, .67, 1), violet=(.75, .55, 1), green=(.55, .94, .60), aqua=(.45, .92, .92))
PAIR = (('pink', 'white'), ('blue', 'white'), ('gold', 'aqua'), ('red', 'gold'), ('violet', 'green'), ('aqua', 'pink'), ('blue', 'gold'), ('gold', 'red'), ('green', 'gold'), ('violet', 'pink'))
SHOW = ((0, 'kiku', 470, 150, 'gold', 'gold'), (6.3, 'botan', 438, 166), (8.9, 'botan', 498, 150), (13.6, 'senrin', 466, 160), (18, 'kiku', 444, 152), (20.9, 'botan', 500, 164), (25, 'yanagi', 470, 138, 'gold', 'gold'), (33, 'kiku', 438, 160), (34.3, 'botan', 504, 152),
        (36, 'senrin', 468, 172), (38.2, 'kiku', 482, 138, 'white', 'gold'), (41, 'yanagi', 446, 144, 'gold', 'gold'), (42.3, 'yanagi', 500, 150, 'gold', 'gold'))
round_ = lambda x: math.floor(x + .5)
EPS = 1e-6


class Guests:
    def __init__(self, folder):
        self.ix, self.folder, self.open = json.load(open(folder + '/guests.json')), folder, {}
        self.xy = None

    def data(self, name):
        if name not in self.open:
            at, size = self.ix[name]['z']
            with open(self.folder + '/guests.bin', 'rb') as f:
                f.seek(at)
                b = f.read(size)
            self.open[name] = b if name == 'flock' else zlib.decompress(b)
        return self.open[name]

    # every bird: (drawing, x, y, haze, flags, glides). Flags: 1 looks the other way, 2 in front of the tree. An empty place: None
    def cranes(self, t):
        C, T, out = self.ix['crane'], 26, []
        P, Q = C['way']
        f, eye, mid = C['cam']
        D = [q - p for p, q in zip(P, Q)]
        L = math.hypot(*D)
        hx, hz = D[0] / L, D[2] / L
        for n, (back, side, up, o, young) in enumerate(FLOCK):
            k = t / T - back / L
            if k < -.02 or k > 1:
                out.append(None)
                continue
            w = (t - o * .15) * (16.6 if young else 15) + EPS
            u = (math.floor(w) + n * (31 if young else 0)) % 98
            i = (u + 6) % 16 if u < 80 else 6
            b = .05 * math.cos((i - 2) / 16 * 6.283)
            X = P[0] + D[0] * k - hz * side + .16 * math.sin(t * .43 + n * 2.3)
            Z = P[2] + D[2] * k - hx * side
            Y = P[1] + D[1] * k + up + b + .10 * math.sin(t * .6 + n * 1.9)
            s = f / -Z
            size = max(0, min(C['n'] - 1, round_(k * (C['n'] - 1))))
            out.append(((C['n'] * C['b'] if young else 0) + size * C['b'] + i, mid + X * s, eye - Y * s, round_(max(0, 20 - s) * 2.2), 0, 1))
        return out

    def flock(self, t):
        """the birds of the evening: (x, y, wings, half its width). In the end they settle in the forest one by one"""
        F = self.ix['flock']
        if self.xy is None:
            b = self.data('flock')
            self.xy = struct.unpack(f'<{len(b) // 2}h', b)
        n, m, at = F['n'], F['m'], self.xy
        u = t * F['f']
        k = math.floor(u)
        f = u - k
        out = []
        for i in range(n):
            if u >= F['down'][i] or k >= m - 1:
                out.append(None)
                continue
            z = []
            for c in (0, 1):
                a, b, d, e = (at[(max(0, min(m - 1, j)) * n + i) * 2 + c] / 4 for j in (k - 1, k, k + 1, k + 2))
                z.append(.5 * (2 * b + (d - a) * f + (2 * a - 5 * b + 4 * d - e) * f * f + (3 * b - a - 3 * d + e) * f * f * f))
            w = math.floor(t * (13 + 3 * hash_(i + 2)) + i * 1.7 + EPS)
            rest = hash_(w // 22 + i * 7.1) < .3
            out.append((z[0], z[1], 1 if rest else (0, 1, 2, 1)[w % 4], 1 if i % 3 else 2))
        return out

    def birds(self, t, p, season):
        end = p['gone'] if p.get('gone') is not None else PASS['birds'] - 5
        perch, out = PERCH['bare' if season == 3 else 'leaf'], []
        curve = lambda a, b, c, u: [(1 - u) * (1 - u) * a[i] + 2 * u * (1 - u) * b[i] + u * u * c[i] for i in (0, 1)]
        flap = lambda k: ('up', 'mid', 'low', 'mid')[k % 4] if k % 17 < 11 else 'shut'

        def dip(k):
            m = k % 17
            return -m * .35 if m < 11 else -3.85 + ((m - 11) / 6) ** 2 * 3.85
        for n in range(3):
            seed = p['a'] * .7 + n * 13.7
            come, way, go, B = n * .75 + .5 * hash_(seed), 3.1, end + (.0, .45, .2)[n] + .25 * hash_(seed + 1), perch[n]
            if t < come:
                out.append(None)
                continue
            if t < come + way:
                u, k = 1 - (1 - (t - come) / way) ** 1.35, math.floor((t - come) * 15 + EPS)
                x, y = curve((372 + n * 22, -14 - n * 6), (520, 232), (B[0][0] - 5, B[0][1] - 9), u)
                near = t > come + way - .42
                out.append((WING['brake' if near else flap(k)], x, y + (0 if near else dip(k) * (1 - u)), 0, 3, 1))
                continue
            if t < go:
                i, T, flip, pose, hop = 0, come + way, 1, 'down', 0
                for j in range(60):
                    if T > t:
                        break
                    h, x = hash_(seed + j * 3.3), hash_(seed + j * 5.1 + 2)
                    long = .55 + 1.9 * h * h if j else .27
                    pose = SIT[0 if x < .34 else 1 if x < .56 else 2 if x < .72 else 3 if x < .82 else 5 if x < .90 else 4] if j else 'down'
                    if j:
                        flip = 1 if hash_(seed + j * 2.9) < .5 else 0
                    if j > 1 and .34 < x < .56 and hash_(seed + j) < .75:
                        o = i
                        i = max(0, min(2, i + (1 if hash_(seed + j * 1.3) < .5 else -1)))
                        if i != o:
                            flip, pose = 1 if B[i][0] > B[o][0] else 0, 'sit'
                            if t < T + .2:
                                hop = 2 if t < T + .13 else 1
                    T += long + 1.4 if pose == 'puff' else long
                if t > go - .16:
                    pose = 'down'
                out.append((SIT.index(pose), B[i][0], B[i][1] - hop, 0, flip + 2, 0))
                p[f'at{n}'] = B[i]
                continue
            B1, u = p.get(f'at{n}') or B[0], (t - go) / 2.7
            if u >= 1:
                out.append(None)
                continue
            k = math.floor((t - go) * 15 + EPS)
            x, y = curve((B1[0], B1[1] - 5), (560, 150 if n == 1 else 196), (300 + n * 40, -20 - n * 9), u ** 1.25)
            out.append((WING[('up', 'low', 'up', 'low', 'up', 'mid', 'low', 'mid')[k] if k < 8 else flap(k)], x, y + (0 if k < 8 else dip(k)), 0, 2, 1))
        return out

    def fire(self, t, p, drift):
        """a quiet beginning, pauses, a hanging willow in the middle and two of them at the end. Every show has other colours and other places.
        bursts: (drawing, x, y, mirrored, how bright, colour, colour of the heart), rockets: (x, y, length, brightness), smoke: (x, y, size, thickness), light on the land: colour and place"""
        kinds, dr = self.ix['fire']['kinds'], self.ix['fire']['d']
        sd = p['a'] * .31
        first, total = math.floor(hash_(sd) * len(PAIR)), 0
        flash, bursts, rockets, smoke, lanes = [0, 0, 0, 0, 0], [], [], [None] * 8, []
        for i, s in enumerate(SHOW):
            t0, kind, x0, y0 = s[:4]
            j = lambda n: hash_(sd + i * 3.1 + n) - .5
            at, x, y = t0 + (j(1) * .7 if i else 0), x0 + j(2) * 18, y0 + j(3) * 14
            u = t - at
            if u < 0:
                continue
            A, B = s[4:] if len(s) > 4 else PAIR[(first + i * 3) % len(PAIR)]
            if u < CLIMB:
                k, start = u / CLIMB, 470 + (x - 470) * .4
                v = 1 - (1 - k) ** 1.8
                if len(rockets) < 4:
                    rockets.append((start + (x - start) * v, 284 - (284 - y) * v, 7 + 20 * (1 - k), min(1, k * 8) * min(1, (1 - k) * 7)))
                    lanes.append((i, rockets[-1]))
                continue
            e = u - CLIMB
            f, O = math.floor(e * 15 + 1e-3), kinds[kind]
            hot = (O[2 + min(f, O[1] - 1)] or 0) * min(1, e / .26) * max(0, 1 - e / (O[1] / 15))
            c, h = SPARK[A], SPARK[B]
            turn = soft((e / (O[1] / 15) - .32) / .2) if kind == 'kiku' else 0
            m = [a + (b - a) * turn for a, b in zip(c, h)]
            if f < O[1] and len(bursts) < 6:
                _, w, _, ox, oy, _ = dr[O[0] + f]
                flip = 1 if j(4) < 0 else 0
                bursts.append((O[0] + f, round_(x) + (-ox - w + 1 if flip else ox), round_(y) + oy, flip, hot, m, h))
                weight = hot * (.8 if kind == 'yanagi' else .7 if kind == 'senrin' else 1)
                for q in range(3):
                    flash[q] += m[q] * weight
                flash[3] += x * weight
                flash[4] += y * weight
                total += weight
            if .35 < e < 13:      # every puff keeps its place in the list, so that it can move smoothly from breath to breath
                far = drift(p['a'] + t) - drift(p['a'] + at + CLIMB)
                n = i % 8 if smoke[i % 8] is None else next((q for q in range(8) if smoke[q] is None), None)
                if n is not None:
                    smoke[n] = (x - far * 26 - e * 1.1, y + 4 + e * 1.2, (44 if kind == 'senrin' else 34) + e * 2.6, .62 * min(1, (e - .35) / 1.6) * (1 - e / 13) ** 1.3)
        if total > 0:
            flash[3] /= total
            flash[4] /= total
            q = min(1, .85 / total)
            flash[:3] = [v * q for v in flash[:3]]
        else:
            flash[3:] = 470, 160
        return bursts, rockets, smoke, flash, lanes

    def at(self, t, v):
        """what passes by at this moment. v: the director"""
        p = v.pass_
        if not p or t < p['a'] - 1e-6 or t > p['a'] + PASS[p['n']]:
            return None
        n, u = p['n'], t - p['a']
        if n == 'cranes':
            return n, self.cranes(u)
        if n == 'flock':
            return n, self.flock(u)
        if n == 'birds':
            return n, self.birds(u, p, v.season)
        if n == 'fire':
            return n, self.fire(u, p, v.drift), u
        return n, u
