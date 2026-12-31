# book.py  writes what will happen in the valley during the next minutes into one picture, the book. The painting programs of the terminal read it there.
# Only the standard library. A moment is one tick, a fifteenth of a second; 24 ticks are one breath
import json
import math
import os
import struct
import zlib
from layout import L, PB, BW, LOW, ROOM, TABS, MAIN, SIDE, UP, ROWS, NBR, OUTFITS, REC
from light import light, mist_tone, storm_tones, sun, tones
from guests import Guests

PAPER = bytes((0x22, 0x1a, 0x2c))
curve = lambda v: 0 if v <= 0 else 255 if v >= 1 else round(255 * (v * 12.92 if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055))      # a colour is stored so that the terminal's own conversion gives it back
CURVE = bytes(curve(i / 255) for i in range(256))
FINE = [curve(i / 2550) for i in range(2551)]
BACK = 12288      # how far back in the book a row of points may lie that was drawn before
num = lambda *v: b''.join(x.to_bytes(3, 'big') for x in v)
three = lambda *v: bytes(max(0, min(255, round(x))) for x in v)
KIND = dict(cranes='fly', birds='fly', flock='swarm', train='train', fire='fire')      # which part of the painting program each visitor needs


def twelve(x):
    """one of two numbers that share a point of the book"""
    return max(0, min(4095, round(x)))


def slant(t, u):
    """how the raindrops fall in a breath, 0 to 255: always a little to the left, much more in a gust (u: seconds since it came)"""
    a, b = min(max(u / 1.4, 0), 1), min(max((u - 4.8) / 2.6, 0), 1)
    return round((.14 + .05 * math.sin(t * .31) + .34 * a * a * (3 - 2 * a) * (1 - b * b * (3 - 2 * b))) * 425)


class Shelf:
    """all drawings and paintings, unpacked only when somebody needs them"""

    def __init__(self, folder):
        self.films, self.stage = (json.load(open(f'{folder}/{n}.json')) for n in ('films', 'stage'))
        self.folder, self.open, self.first, self.guests = folder, {}, {}, Guests(folder)

    def _read(self, name, at, size):
        with open(f'{self.folder}/{name}.bin', 'rb') as f:
            f.seek(at)
            return zlib.decompress(f.read(size))

    def storm(self):
        """the two banks of rain clouds: which tile lies where, then the tiles"""
        if 'storm' not in self.open:
            ix = json.load(open(self.folder + '/clouds.json'))['storm']
            with open(self.folder + '/clouds.bin', 'rb') as f:
                f.seek(ix['z'][0])
                self.open['storm'] = dict(ix, data=zlib.decompress(f.read(ix['z'][1])))
        return self.open['storm']

    def picture(self, name):
        if name not in self.open:
            self.open[name] = self._read('stage', *self.stage[name])
        return self.open[name]

    def film(self, name):
        """the bytes of a film and where each drawing begins"""
        if name in self.first:
            b = self.open.pop(name, None)
            if b is not None:
                self.open[name] = b      # used last, forgotten last
                return b, self.first[name]
        F = self.films[name]
        b = self.open[name] = self._read('films', *F['z'])
        if name not in self.first:
            at, places = F.get('m', 0) * 66, []
            for d in F['d']:
                places.append(at)
                at += (d[0] if d else 0) * 3
            self.first[name] = places
        kept = [k for k in self.open if k in self.films and k != 'cat']
        while len(kept) > 8:
            del self.open[kept.pop(0)]
        return b, self.first[name]


class Book:
    """one book: put breaths into it until it is full, then bind it"""

    def __init__(self, shelf, season, night, first, shift=0, sky=None):
        self.shelf, self.season, self.night, self.first, self.shift = shelf, season, night, first, shift      # first: number of its first breath on the clock of the terminal; the director's own clock is that many breaths behind (it stands still while nobody looks)
        self.records, self.blocks, self.where = [], b'', {}
        self.him, self.cats, self.lists, self.ink, self.toys = {}, {}, {}, [], []      # who already is in the book
        self.himdir, self.catdir, self.listing = [], [], []
        self.rows, self.inked, self.kept, self.known = [], 0, {}, {}      # known: rows of points that are in the book already
        self.visit, self.rain, self.guestdir, self.seen, self.guestblocks = None, False, [], {}, b''      # who passes by (one visitor in a book at most), does it rain
        self.sky = sky or (b'', b'', 0, 'day', None, 0, 0)      # the clouds of these minutes: map, tiles, where the strips begin, the two lights on them and how far between them at the beginning and at the end

    def size(self):
        return L['BLOCKS'] + len(self.sky[1]) // 3 + len(self.blocks) // 3 + sum(len(t) for t in self.toys) // 3 + 8 * (len(self.himdir) + len(self.catdir)) + 22 * len(self.listing) + self.inked + 3 * len(self.guestdir) + len(self.guestblocks) // 3 + (64 if self.visit else 0) + (self.shelf.storm()['n'] + 8 * (len(self.records) + 2) if self.rain else 0)

    @property
    def needs(self):
        """the parts of the painting program without which this book cannot be read"""
        return frozenset(([KIND[self.visit[0]]] if self.visit else []) + (['rain'] if self.rain else []))

    # ---- drawings
    def _list(self, film, body, k):
        key = film, k
        if key not in self.lists:
            self.lists[key] = len(self.listing)
            self.listing.append(body[k * 66:k * 66 + 66])
        return self.lists[key]

    def _keep(self, data):
        at = self.inked
        self.ink.append(data)
        self.inked += len(data) // 3
        return at

    def _draw(self, body, at, size, h, light):
        """one drawing: a table of its rows and their points. A row that was drawn a moment ago is not written again (with the light of a lantern on it every row is new)"""
        here, known, new, table, data = self.inked, self.known, h, [], []
        for y in range(at, at + h * 3, 3):
            t = int.from_bytes(body[y:y + 3], 'big')
            k = t >> 19
            if not k:
                table.append(BACK)
                continue
            a = at + (t & 16383) * 3
            r = body[a:a + k * 3]
            p = None if light else known.get(r)
            if p is None or here - p > BACK:
                p = here + new
                if not light:
                    known[r] = p
                data.append(r)
                new += k
            table.append(t & ~16383 | p - here + BACK)
        if light:
            data.append(body[at + light * 3:at + size * 3])
            assert new == light
        return self._keep(num(*table) + b''.join(data))

    @staticmethod
    def cloth(film, F, i):
        """do they sit on a blanket at this moment? Then no snow and no blades of grass lie over them"""
        if not any(str(x).startswith('tea') for x in (film, F.get('frm'), F.get('to'))):
            return False
        t = F['k'][i]
        return t >= 134 if film.startswith('come_') else t < 118 if film.startswith('leave_') else True

    def drawing(self, film, i, row):
        key = film, i, row
        if key in self.him:
            return self.him[key]
        F, (body, places) = self.shelf.films[film], self.shelf.film(film)
        size, w, h, ox, oy, split, m1, m2, lit = F['d'][i]
        if row not in self.rows:
            if len(self.rows) >= OUTFITS:
                return None
            self.rows.append(row)
        at = self.kept.get((film, i)) if size else 0      # the same drawing in other clothes needs no second copy
        if at is None:
            at = self.kept[film, i] = self._draw(body, places[i], size, h, lit)
        j = i * 9 if F['kind'] == 'act' else 0
        sh, lamp = F['sh'][j:j + 9], F.get('lamp')
        s = [((round(sh[k] / 10 * 4) + 256) << 14) | (round(sh[k + 1] / 10 * 4) << 6) | min(63, sh[k + 2]) for k in (0, 3, 6)]
        flags = (1 if F.get('far') else 0) | (4 if film == 'picnic' or F.get('to') == 'picnic' or self.cloth(film, F, i) else 0)
        tall = h
        if lamp:
            x, y, p = lamp[i * 3:i * 3 + 3] if F['kind'] == 'act' else lamp[:3]
            assert sh[7] == 0, film
            flags |= 2
            if size and not flags & 1:      # a lantern in the tree is not part of their shadow: how tall they are themselves, from the ground up to the first empty row
                tall = next((h - 1 - y for y in range(h - 1, -1, -1) if not body[places[i] + y * 3] >> 3), h)
            s[2] = ((round((x + 80) * 4)) << 14) | (max(0, min(255, round((y + 100) * 2))) << 6) | round(p * 63)
        n = self.him[key] = len(self.himdir)
        self.himdir.append((at, self.rows.index(row) << 18 | flags << 20, (w, h, split, ox + 128, oy + 128, tall), (self._list(film, body, m1) << 12 | self._list(film, body, m2)) if size else 0, lit, s))
        return n

    def cat(self, i):
        if i not in self.cats:
            body, places = self.shelf.film('cat')
            size, w, h, ox, oy = self.shelf.films['cat']['d'][i]
            self.cats[i] = len(self.catdir)
            self.catdir.append((self._draw(body, places[i], size, h, 0), 0, (w, h, h, ox + 128, oy + 128, 0), 4095 << 12 | 4095, 0, (0, 0, 0)))
        return self.cats[i]

    def _block(self, words):
        b = num(*words)
        if b not in self.where:
            self.where[b] = len(self.blocks) // 72
            self.blocks += b
        return self.where[b]

    # ---- one breath: 24 ticks as the director wrote them down
    def pair(self, ticks):
        him, cat = [], []
        for x in ticks:
            n = 1023 if x['i'] < 0 else self.drawing(x['f'], x['i'], x['row'])
            if n is None or n > 1023:
                return None
            him.append(n << 14 | round(x['fd'] * 15) << 10)
            c = x['cat']
            if c:
                cat.append(self.cat(c[0]) << 15 | self._place(c[1], c[2]))
            else:
                a = self.shelf.films[x['f']].get('at') if x['i'] >= 0 else None
                cat.append(511 << 15 | (self._place(a[x['i'] * 2], a[x['i'] * 2 + 1]) | 1 if a and a[x['i'] * 2] is not None else 0))
        if len(self.catdir) > 510 or len(self.himdir) > 1022:
            return None
        return self._block(him) << 12 | self._block(cat)

    def rest(self, ticks):
        """like pair, but never more than still fits"""
        mark = self._mark()
        p = self.pair(ticks)
        if p is None or self.size() > ROOM:
            self._undo(mark)
            return None
        return p

    @staticmethod
    def _place(x, y):
        x, y = min(255, round(x) + 96), max(0, round(y))      # a paw may be a little below the ground. Far beyond the right edge nobody sees its shadow
        assert 0 <= x < 256 and 0 <= y < 64, (x, y)
        return x << 7 | y << 1

    def add(self, ticks, after, k, blank=False):
        """ticks: this breath; after: the first ticks of the next one (a gust announces itself); k: how far between the two lights of this book. False: it does not fit any more"""
        if len(self.records) >= NBR - 1:
            return False
        mark = self._mark()      # first of all, so that a breath that does not fit leaves nothing behind
        t = (self.first - self.shift + len(self.records)) * 24
        pair = 0 if blank else self.pair(ticks)
        gust = max([x['g'] for x in ticks] + [x['g'] for x in after])
        g = t - round(gust * 15)      # ticks since it reached them, at the beginning of this breath
        g = g + 32 if -30 < g < 112 else 255
        x = ticks[0]
        toy = 0 if blank else self._toy(ticks)
        guest = (0, 0) if blank else self._guest(ticks, after[0] if after else ticks[-1], t / 15)
        if not blank and (x['wet'] > 0 or x['pour'] > 0 or x.get('bow', 0) > 0 or (after and (after[0]['wet'] > 0 or after[0].get('bow', 0) > 0))):
            self.rain = True
        if pair is None or guest is None or self.size() + 8 * 24 * 2 > ROOM:
            self._undo(mark)
            return False
        self.records.append([pair, (g, k * 255, x.get('bow', 0) * 255), round(x['X'] * 512), (x['front'] * 127, x['pour'] * 255, x['fall'] * 255), (x['cap'] * 90, x['fur'] * 130, x['lamps']), toy, (255, 0, 255) if blank else self._where(ticks), None, *guest, round(x.get('mist', 0) * 255)])
        return True

    def _where(self, ticks):
        """the part of the picture in which the two and the cat are during this breath: left, right, top. Everywhere else nobody has to look for them"""
        x0, x1, y0, films, seen = 999, 0, 999, self.shelf.films, set()
        for t in ticks:
            c = t['cat']
            key = t['f'], t['i'], c and tuple(c)
            if key in seen:
                continue
            seen.add(key)
            boxes = []
            if t['i'] >= 0:
                F = films[t['f']]
                if F.get('lamp'):
                    return 0, 255, 0      # the light of a lantern reaches far
                _, w, h, ox, oy = F['d'][t['i']][:5]
                j = t['i'] * 9 if F['kind'] == 'act' else 0
                boxes += [(ox - 9, ox + w + 9, oy - 3)] + [(F['sh'][k] / 10 - F['sh'][k + 1] / 10 - 8, F['sh'][k] / 10 + F['sh'][k + 1] / 10 + 8, -20) for k in (j, j + 3, j + 6) if F['sh'][k + 1]]
                a = F.get('at')
                if a and a[t['i'] * 2] is not None:
                    boxes.append((a[t['i'] * 2] - 20, a[t['i'] * 2] + 22, -20))
            if c:
                _, w, h, ox, oy = films['cat']['d'][c[0]]
                boxes += [(27 + c[1] + ox - 9, 27 + c[1] + ox + w + 9, oy - c[2] - 3), (28 + c[1] - 20, 28 + c[1] + 20, -20)]
                if c[3] >= 0:
                    boxes.append((27 + c[4] - 84, 27 + c[4] + 48, -75))
            for a, b, y in boxes:
                x0, x1, y0 = min(x0, a), max(x1, b), min(y0, y)
        return max(0, (548 + x0 - 300) // 2), min(255, (548 + x1 - 300) // 2 + 1), max(0, 346 + y0 - 200)

    def _toy(self, ticks):
        """the leaf (or the snowball, or the firefly) the cat plays with: 26 numbers, first how long it has been playing"""
        T, on = self.shelf.films['cat']['a']['play']['toy'], [x['cat'][3] if x['cat'] else -1 for x in ticks]
        if max(on) < 0:
            return 0
        out, dx = [], next(x['cat'][4] for x in ticks if x['cat'] and x['cat'][3] >= 0)
        i0 = next(k - on[k] for k in range(24) if on[k] >= 0)      # the tick at which it began, counted from this breath
        for j in range(25):
            i = j - i0
            if 0 <= i < len(T) // 2 and (on[j] >= 0 if j < 24 else on[23] >= 0 or i == len(T) // 2 - 1):
                out.append((round((T[i * 2] + dx) * 8) + 1024) << 12 | round(T[i * 2 + 1] * 16) + 1)
            else:
                out.append(0)
        self.toys.append(num(4096 - i0, *out))
        return len(self.toys)

    # ---- who passes by
    def _sprite(self, name, i):
        """one drawing of a visitor: where its points are, how large it is, where it hangs"""
        if (name, i) not in self.seen:
            G = self.shelf.guests
            d, body = G.ix[name]['d'], G.data(name)
            head = 0 if name == 'fire' else 64
            end = d[i + 1][0] if i + 1 < len(d) else len(body) // 3 - head
            at, w, h, ox, oy = d[i][:5]
            self.seen[name, i] = len(self.guestdir)
            self.guestdir.append((self._keep(body[(head + at) * 3:(head + end) * 3]), (w, h, d[i][5] if name == 'fire' else 0), (ox + 128, oy + 128, 0)))
        return self.seen[name, i]

    def _guest(self, ticks, last, start):
        """what passes by during this breath, 25 moments (between two of them the terminal moves everything smoothly). Gives its place and how long the visitor has been here; None: does not fit into this book"""
        P = [x.get('guest') for x in ticks] + [last.get('guest')]
        first = next((p for p in P[:24] if p), None)
        if not first:
            return 0, 0
        who = first[0], next(x['p']['a'] for x in ticks if x.get('guest'))
        if self.visit not in (None, who):
            return None
        self.visit = who
        since = 65536 + round((start - who[1]) * 256)
        name = who[0]
        if name == 'train':
            self._sprite('train', 0)
            return 0, since
        P = [p if p and p[0] == name and (i < 24 or last['p'] and last['p']['a'] == who[1]) else None for i, p in enumerate(P)]
        if name in ('cranes', 'birds'):
            sheet = 'crane' if name == 'cranes' else f'small{self.season}'
            slots, dirs = (6 if name == 'cranes' else 3), self.shelf.guests.ix[sheet]['d']
            box, out = [9999, -9999, 9999, -9999], []
            for i, p in enumerate(P):
                for n in range(slots):
                    b = p[1][n] if p else None
                    if not b:
                        out += (0, 0)
                        continue
                    k, x, y, haze, flags, glides = b
                    x, y = max(-120, min(760, x)), max(-120, min(500, y))
                    after = P[i + 1][1][n] if i < 24 and P[i + 1] else None
                    _, w, h, ox, oy = dirs[k][:5]
                    box = [min(box[0], x - w - 2), max(box[1], x + w + 2), min(box[2], y + oy - 6), max(box[3], y + oy + h + 6)]
                    out += ((self._sprite(sheet, k) + 1) << 9 | min(63, haze) << 3 | (4 if glides and after and after[5] else 0) | flags, round((x + 128) * 4) << 12 | round((y + 128) * 4))
        elif name == 'flock':
            slots, box, out = 32, [9999, -9999, 9999, -9999], []
            for p in P:
                for b in p[1] if p else [None] * 32:
                    if not b or not -60 < b[0] < 700 or not 0 <= b[1] < 500:
                        out.append(0)
                        continue
                    box = [min(box[0], b[0] - 4), max(box[1], b[0] + 4), min(box[2], b[1] - 4), max(box[3], b[1] + 4)]
                    out.append(round((b[0] + 64) * 2) << 13 | round(b[1] * 2) << 3 | b[2] << 1 | b[3] - 1)
        else:
            return self._fireworks(P, since)
        if box[0] > box[1]:
            return 0, since
        lim = [max(0, min(1023, math.floor(v) + 128)) for v in box]
        return self._put([slots % 16 << 20 | lim[0] << 10 | lim[1], lim[2] << 12 | lim[3]] + out), since

    def _put(self, words):
        at = len(self.guestblocks) // 3 + 1
        self.guestblocks += num(*words)
        return at

    def _fireworks(self, P, since):
        """smoke at the beginning and at the end of this breath, rockets for 25 moments, then for each tick the light on the land and the list of its bursts"""
        P = [p[1] if p else None for p in P]
        ends = [next(p for p in P if p), next(p for p in reversed(P) if p)]
        box, puffs = [9999, -9999, 9999, -9999], []
        pack = lambda a, b: max(0, min(4095, round(a))) << 12 | max(0, min(4095, round(b)))
        for n in range(8):
            a, b = (p[2][n] for p in ends)
            if not a and not b:
                puffs += (0, 0, 0, 0)
                continue
            a, b = a or (*b[:3], 0), b or (*a[:3], 0)
            for x, y, r, w in (a, b):
                box = [min(box[0], x - r * 2.26), max(box[1], x + r * 2.26), min(box[2], y - r * 1.74), max(box[3], y + r * 1.74)]
                puffs += (pack((x + 128) * 4, (y + 128) * 4), pack(r * 16, w * 4000))
        lim = [max(0, min(1023, math.floor(v) + 128)) for v in box] if box[0] < box[1] else [1, 0, 1, 0]
        out, rockets = [lim[0] << 12 | lim[1], lim[2] << 12 | lim[3]] + puffs, []
        for p in P:      # two places for rockets, so that each keeps its own
            two = [0, 0, 0, 0]
            for i, r in p[4] if p else ():
                two[i % 2 * 2:i % 2 * 2 + 2] = pack((r[0] + 128) * 4, (r[1] + 128) * 4), pack(r[2] * 64, r[3] * 4000)
            rockets += two
        heads, lists, start = [], [], len(out) + len(rockets) + 72
        for p in P[:24]:
            bursts = p[0] if p else []
            heads += ((start + len(lists)) << 8 | len(bursts), int.from_bytes(three(*(v * 255 for v in p[3][:3])), 'big') if p else 0, pack(*p[3][3:]) if p else 0)
            for k, x, y, flip, hot, m, h in bursts:
                lists += (self._sprite('fire', k) << 9 | flip << 8 | round(hot * 255), pack(x + 128, y + 128), *(int.from_bytes(three(*(v * 255 for v in c)), 'big') for c in (m, h)))
        return self._put(out + rockets + heads + lists), since

    def _mark(self):
        return len(self.blocks), len(self.himdir), len(self.catdir), len(self.listing), len(self.ink), self.inked, len(self.toys), len(self.rows), len(self.guestdir), len(self.guestblocks), self.visit, self.rain

    def _undo(self, m):
        self.blocks = self.blocks[:m[0]]
        self.where = {k: v for k, v in self.where.items() if v < m[0] // 72}
        for name, keep in (('him', m[1]), ('cats', m[2]), ('lists', m[3])):
            setattr(self, name, {k: v for k, v in getattr(self, name).items() if v < keep})
        del self.himdir[m[1]:], self.catdir[m[2]:], self.listing[m[3]:], self.ink[m[4]:], self.toys[m[6]:], self.rows[m[7]:]
        self.inked = m[5]
        self.seen = {k: v for k, v in self.seen.items() if v < m[8]}
        del self.guestdir[m[8]:]
        self.guestblocks, self.visit, self.rain = self.guestblocks[:m[9]], m[10], m[11]
        self.kept = {k: at for k, at in self.kept.items() if at < m[5]}
        self.known = {k: at for k, at in self.known.items() if at < m[5]}

    # ---- binding
    def bind(self, rest, anchor, opens, h0, h1, closes=0, rest2=None, breaths=None):
        """rest: the pair that goes on when the book is over; anchor: when its clock began (sixteenths of a second); opens, closes: the ticks at which the valley opens and closes; h0, h1: the hour at its beginning and end; rest2: what goes on in every second breath (a sleeper breathes slowly); breaths: it ends after so many"""
        S, s = self.shelf, self.season
        a, b = light(h0), light(h1)
        if breaths:
            self.records = self.records[:breaths + 1]
        n = min(breaths or 999, len(self.records))
        recs = self.records if len(self.records) > n else self.records + [self.records[-1]]
        for i, r in enumerate(recs):      # how far the wind can carry the smoke: it is eleven and a half seconds old at most
            r[7] = (max(0, 477.5 - 24 - (recs[min(n, i + 1)][2] - recs[max(0, i - 8)][2]) / 512 * 24 - 300), slant((self.first - self.shift + i) * 1.6, (r[1][0] - 32) / 15 if r[1][0] < 255 else -1), r[10])
        blocks = L['BLOCKS']
        toys = blocks + len(self.blocks) // 3
        him = toys + sum(len(t) for t in self.toys) // 3
        cats = him + 8 * len(self.himdir)
        lists = cats + 8 * len(self.catdir)
        ink = lists + 22 * len(self.listing)
        assert ink <= LOW
        G, name = S.guests, self.visit and self.visit[0]
        guestdir = ink + self.inked
        paints = guestdir + 3 * len(self.guestdir)
        flights = paints + (64 if name else 0)
        weather = flights + len(self.guestblocks) // 3
        lamps = weather + (S.storm()['n'] if self.rain else 0)
        used = lamps + (8 * (n + 1) if self.rain else 0)
        above, tiles, starts, A, B, k0, k1 = self.sky
        assert used + len(tiles) // 3 <= ROOM, (used, len(tiles) // 3, ROOM)
        assert self.first < 1 << 15 and n < 512
        head = [bytes((78, 71, 1)), num(used, anchor & 0xffffff, self.first << 9 | n, max(0, opens), max(0, closes), him, lists, cats, rest, rest if rest2 is None else rest2, toys)]
        head = b''.join(head) + num(guestdir, weather, any(r[10] for r in recs), 0)
        assert len(head) == 48
        for v, h, far in ((a, h0, k0), (b, h1, k1)):
            sat = 1 - .46 * soft((h - 15.9) / 1.5) * (1 - soft((h - 19.4) / 1.4)) - .24 * soft((h - 5) / 1) * (1 - soft((h - 7.6) / 2))
            rows = v['m'] + v['cloud'] + [[v['night'], self.phase / 29.53, sat], [far, 0, 0], mist_tone(v)]
            head += b''.join(bytes(curve(c) for c in r) for r in rows)
            (right, near), strong, (x, y), bright, red = sun(h, s, .5 - .5 * math.cos(6.2832 * self.phase / 29.53))
            head += num(*(twelve(u) << 12 | twelve(w) for u, w in ((right * 200 + 2048, near * 200 + 2048), (x * 4, y * 4 + 1024)))) + bytes(curve(c) for c in (strong, bright, red)) + bytes(3)
        dark = b['night'] > .25 or b['m'][0][0] < .62
        head = head.ljust(192, b'\0')
        head = head[:47 * 3] + bytes((curve(1 if dark else .35), 0, 0)) + num(lamps, paints, starts | self.night << 23) + b''.join(bytes(curve(x * (.4 + .6 * m)) for x, m in zip(c, [(p + q) / 2 for p, q in zip(a['m'][0], b['m'][0])])) for c in BOW)
        head = head.ljust(192, b'\0')
        T, paint = {'HEAD': head}, S.picture(f'paint{s}{self.night}')      # T: the small tables; the sheet holds the painting, the mill and its wheel one after the other
        cut = L['BREATHS'] * 3, (L['BREATHS'] + 25 * 70) * 3
        out, T['HOUSE'], T['WHEEL'] = [paint[:cut[0]]], paint[cut[0]:cut[1]], paint[cut[1]:]
        for sheet, wide, step, extra in (('pal', 256, 1, 0), ('hpal', 64, 4, 3)):
            P, two = S.picture(sheet), []
            for v in (a, b):
                x, y = (P[((s * 6 + v[r]) * step + extra) * wide * 3:][:wide * 3] for r in 'ab')
                k = v['k'] * 10
                two.append(bytes(FINE[round(p * 10 + (q - p) * k)] for p, q in zip(x, y)))
            T[sheet.upper()] = b''.join(two)
        two = [b''.join(bytes(curve(x) for x in c) for c in tones(n or A)) for n in (A, B)]
        T['PAL'] = b''.join(T['PAL'][n * 768:n * 768 + 285] + two[n] + T['PAL'][n * 768 + 330:n * 768 + 768] for n in (0, 1))      # numbers 95 to 109 of the colour table: the clouds, once in each light
        T['RIDGE'], T['STORM'] = S.picture('ridge'), b''.join(bytes(curve(x) for x in c) for v in (a, b) for c in storm_tones(v))
        T['DUSK'] = S.picture('dusk').translate(CURVE)
        T['SHORE'], T['MOON'], T['BLADE'] = S.picture('shore'), S.picture('moon'), S.picture('blade3' if s == 3 else 'blade0')
        M = S.picture('mpal')
        T['MPAL'] = (M[:192] + b''.join(M[r * 768 + 192:r * 768 + 768] for r in (self.rows + [1] * OUTFITS)[:OUTFITS])).translate(CURVE)
        out.append(b''.join(num(r[0]) + three(*r[1]) + num(r[2]) + three(*r[3]) + three(*r[4]) + num(r[5]) + three(*r[6]) + three(*r[7]) + num(r[8] and flights + r[8] - 1, r[9]) for r in recs).ljust(NBR * REC * 3, b'\0'))
        out.append(S.picture(f'leaves{s}{self.night}').ljust(6000 * 3, b'\0'))      # the crown of the old tree
        out.append(above.ljust((L['BLOCKS'] - L['SKYMAP']) * 3, b'\0'))
        out.append(self.blocks)
        out += self.toys
        for D in (self.himdir, self.catdir):
            out += [num(at + ink | extra) + bytes(box) + num(m, lit, *sh) for at, extra, box, m, lit, sh in D]
        out += self.listing + self.ink
        out += [num(at + ink) + bytes(size) + bytes(place) for at, size, place in self.guestdir]
        if name:
            sheet = dict(cranes='crane', birds=f'small{s}', train='train').get(name)
            out.append(G.data(sheet)[:192] if sheet else bytes(192))
            out.append(self.guestblocks)
        if self.rain:
            out.append(S.storm()['data'])
            for r in recs:      # no sun under rain clouds: the light of every single breath
                out.append(b''.join(bytes(curve(c) for c in v) for v in wet_light(light((h0 + (h1 - h0) % 24 * r[1][1] / 255) % 24), under(r[3][0] / 127))) + bytes(6))
        data = b''.join(out)
        assert len(data) == used * 3, (len(data) // 3, used)
        tables = bytearray(TABS * 3)
        for name, b in T.items():
            tables[(L[name] - ROOM) * 3:(L[name] - ROOM) * 3 + len(b)] = b
        assert len(tables) == TABS * 3
        return data.ljust(ROOM * 3 - len(tiles), b'\0') + tiles + bytes(tables)

    phase = 14.8


BOW = (1, 1, 1), (.80, .62, .98), (.62, .66, .99), (.52, .86, .97), (.60, .96, .72), (.96, .97, .58), (1, .80, .50), (1, .60, .54)      # the light within the rainbow, then its colours from the inside to the outside


def under(f):
    """how much the rain clouds take the sun from us. f: where the front is, 0 to 2. The same rule as in the painting program"""
    return soft((f - .42) / .32) if f < 1 else 1 - soft((f - 1.52) / .34)


def wet_light(L, wet):
    """the six lights of an hour under clouds: on them, at their edge, on smoke, two of the lake, lamps"""
    m, o = L['m'], L['cloud']
    mid = o[1][0] * .3 + o[1][1] * .59 + o[1][2] * .11
    to = lambda a, b, k: [x + (y - x) * k * wet for x, y in zip(a, b)]
    return [to(m[0], [c * .55 + mid * .32 + .10 + .12 * L['night'] for c in o[1]], .62), to(m[1], [c * .92 for c in o[2]], .75), to(m[2], [c * 1.12 for c in o[1]], .8), to(m[3], (.80, .84, .88), .75), [v * (1 - .55 * wet) for v in m[4]], [max(v, w * wet) for v, w in zip(m[5], (.75, .42, .18))]]


def soft(u):
    u = max(0, min(1, u))
    return u * u * (3 - 2 * u)


def png(data, path, paper=PAPER):
    """the numbers as a picture, 576 x 690 points. Not packed: writing and opening it costs next to nothing"""
    rows, wide, small, side = [], MAIN * 3, UP * 3, SIDE * 3
    blank, cut, tables = paper * (BW - UP), LOW * 3, ROOM * 3
    for r in range(ROWS - PB - 1, -1, -1):
        rows += (b'\0', blank, data[cut + r * small:cut + r * small + small])
    for r in range(PB - 1, -1, -1):
        rows += (b'\0', data[r * wide:r * wide + wide], data[tables + r * side:tables + r * side + side])
    chunk = lambda n, b: struct.pack('>I', len(b)) + n + b + struct.pack('>I', zlib.crc32(n + b))
    b = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', BW, ROWS, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(b''.join(rows), 1)) + chunk(b'IEND', b'')
    with open(path + '.new', 'wb') as f:
        f.write(b)
    os.replace(path + '.new', path)
