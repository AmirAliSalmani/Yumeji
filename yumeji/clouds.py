# clouds.py  the clouds of every day: which ones drift by, and when. That depends only on the clock, so all windows show the same sky, and it goes on where it was after a pause.
# They lie in two long strips that the wind pulls over the picture: far ones that pass slowly behind the mountains (and thin veils high above them), near ones that are faster.
# A strip is made of tiles of 12 x 12 points. In one light a point has four bits: 0 sky, 1 to 7 a cloud from dark to light, 8 to 11 a veil from thin to thick. While the light turns it has six:
# how light it is in the one light and in the other (a veil: 0, and how thick). Only the standard library
import json
import math
import random
import zlib

WIDE, TOP, HIGH, SPEED, SPACE = (66, 80), (24, 84), (19, 9), (.25, .6), (215, 150)      # for both layers: tiles side by side, first row of points, rows of tiles, points a second, points from one cloud to the next
FULL, THIN = bytes.maketrans(b'0123456789ab', b'0' + b'f' * 11), bytes.maketrans(b'0123456789ab', b'000000001234')
MAP = (WIDE[0] * HIGH[0] + WIDE[1] * HIGH[1]) // 2
#        far: how many, which (the largest come first)   near: how many, which   veils   tiny ones far away
MOOD = {'fair': (.75, (3, 12), .60, (0, 22), .45, .55), 'towers': (1., (0, 7), .36, (6, 22), .30, .40), 'clear': (.30, (7, 12), .20, (16, 22), .90, .35), 'flock': (.50, (5, 12), .92, (9, 22), .35, .95)}
TINY = 22      # from this one on the near clouds are so small that they can only be far away: they lie behind the towers and drift with them
DAYS = ('fair',) * 7 + ('towers',) * 5 + ('clear',) * 3 + ('flock',) * 5


def mood(day):
    """what kind of clouds a day has"""
    return DAYS[random.Random(day * 31 + 7).randrange(len(DAYS))]


class Clouds:
    def __init__(self, folder):
        self.ix, self.folder, self.open = json.load(open(folder + '/clouds.json')), folder, {}

    def rows(self, kind, i, lights):
        """a cloud in one light or in two: a long number for each of its rows, and what it covers"""
        key = kind, i, lights
        if key not in self.open:
            at, size, w, h = self.ix[kind][i]
            with open(self.folder + '/clouds.bin', 'rb') as f:
                f.seek(at)
                b = zlib.decompress(f.read(size))
            a = b[:w * h] if kind == 'veil' else b[self.ix['moods'].index(lights[0]) * w * h:][:w * h]
            cover = a.translate(FULL)
            if len(lights) > 1:      # two digits of three bits for each point
                c = a.translate(THIN) if kind == 'veil' else b[self.ix['moods'].index(lights[1]) * w * h:][:w * h]
                both, all_ = bytearray(2 * w * h), bytearray(2 * w * h)
                both[::2], both[1::2] = b'0' * (w * h) if kind == 'veil' else a, c
                all_[::2] = all_[1::2] = cover.replace(b'f', b'7')
                out = [(int(both[y:y + 2 * w], 8), int(all_[y:y + 2 * w], 8)) for y in range(0, 2 * w * h, 2 * w)]
            else:
                out = [(int(a[y:y + w], 16), int(cover[y:y + w], 16)) for y in range(0, w * h, w)]
            while len(self.open) > 40:
                del self.open[next(iter(self.open))]
            self.open[key] = out
        return self.open[key]

    def passing(self, layer, t0, t1, when):
        """the clouds of a layer that can be seen between two moments: what, which one, how far along the way of the wind it lies, its foot. when(t): the day and the hour of the valley"""
        V, D, out = SPEED[layer], SPACE[layer], []
        for k in range(math.floor((t0 * V - 360) / D), math.ceil((t1 * V + 652) / D) + 1):
            x, r = k * D, random.Random(k * 2 + layer)
            day, h = when((x - 640) / V)      # it is decided at the moment at which it comes into the picture
            far, which, near, small, veils, tiny = MOOD[mood(day)]
            late = 17.6 <= h or h < 3.8      # in the evening the sky clears
            a, b, c, d, e, f, g, u, v, w = (r.random() for _ in range(10))
            if layer == 0:
                if a < far * (.42 if late else 1):
                    lo, hi = (max(which[0], 6), 12) if late else which
                    i = lo + int(b * (hi - lo))
                    out.append(('far', i, x + round(c * 60), 233 + round(d * 12) - (4 if self.ix['far'][i][3] < 90 else 0)))
                if e < veils * (.6 if late else 1):
                    i = int(f * len(self.ix['veil']))
                    out.append(('veil', i, x + round(d * 120), 66 + round(b * 82)))
                if g < tiny * (.5 if late else 1):
                    out.append(('near', TINY + int(u * (len(self.ix['near']) - TINY)), x + round(v * 170), 150 + round(w * 58)))
            elif a < near * (.35 if late else 1):
                n = len(self.ix['near'])
                lo, hi = max(small[0], 14 if late else 0), min(small[1], n)
                i = lo + int(b * (hi - lo))
                w, high = self.ix['near'][i][2:4]
                x, foot = x + round(c * 70), max(high + 88, round(198 - .30 * min(w, 170) - (d - .35) * 34))      # small ones are farther away, so they stand lower
                out.append(('near', i, x, foot))
                if w > 85 and e < .4:      # a shred that has come off
                    i = n - 1 - int(f * 3)
                    out.append(('near', i, x + w + 3 + round(e * 30) if d < .5 else x - self.ix['near'][i][2] - 3 - round(e * 30), foot - round(f * 9)))
        return sorted(out, key=lambda q: (('veil', 'near', 'far').index(q[0]) if layer == 0 else 0, q[3], q[2]))      # veils lie behind the others, then the tiny ones; the lower a cloud, the farther in front

    def strips(self, t0, t1, when, A, B=None):
        """what a book needs from t0 to t1 (seconds of the wall clock): the map, the tiles (from the end of the book backwards) and where the strips begin. A, B: the light at its beginning and, if it changes, at its end"""
        lights = (A,) if B is None else (A, B)
        bits, seen, tiles, maps, starts = 4 if B is None else 6, {}, [], b'', []
        for n in (0, 1):
            wide, V = WIDE[n] * 12, SPEED[n]
            at = math.floor(t0 * V / 12) * 12
            starts.append(round((t0 * V - at) * 128))
            rows = [0] * (HIGH[n] * 12)
            for kind, i, x, foot in self.passing(n, t0, t1, when):
                w, h = self.ix[kind][i][2:4]
                y, right = foot - h - TOP[n], (wide - x + at - w) * bits
                for r, m in self.rows(kind, i, lights):
                    if 0 <= y < len(rows):
                        rows[y] = rows[y] & ~(m << right) | r << right if right >= 0 else rows[y] & ~(m >> -right) | r >> -right
                    y += 1
            whole, step, out = (1 << wide * bits) - 1, 12 * bits // 8, []
            for y in range(0, len(rows), 12):
                if not any(rows[y:y + 12]):
                    out += [0] * WIDE[n]
                    continue
                cut = [(r & whole).to_bytes(wide * bits // 8, 'big') for r in rows[y:y + 12]]
                for x in range(0, wide * bits // 8, step):
                    b = b''.join([r[x:x + step] for r in cut])
                    if b not in seen:
                        if b.count(0) == len(b):
                            out.append(0)
                            continue
                        seen[b] = len(tiles) + 1
                        tiles.append(b)
                    out.append(seen[b])
            maps += b''.join([(a << 12 | b).to_bytes(3, 'big') for a, b in zip(out[::2], out[1::2])])
        assert len(tiles) < 4096 and max(starts) < 2048
        return maps, b''.join(reversed(tiles)), starts[0] << 12 | starts[1] << 1 | (1 if B else 0)
