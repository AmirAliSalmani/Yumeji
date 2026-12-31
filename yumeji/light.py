# light.py  the light of the hour: which painting (day or night), two rows of the colour tables and how far between them, and the colours of everything that is not painted. The same numbers as in host.js
import math

LIGHT = {  # light on them, light at their edge, smoke, lake: weaker by, lake: plus, lamps
    'night': ((.52, .56, .85), (.76, .84, 1), (.36, .37, .60), (.62, .68, .84), (.02, .025, .07), (1, .55, .22)),
    'dawn': ((.94, .84, .88), (1, .90, .80), (.90, .82, .87), (.86, .87, .94), (.03, .04, .07), (.45, .25, .10)),
    'day': ((1, 1, 1), (1, 1, .94), (.93, .95, .98), (.74, .86, .94), (.01, .05, .09), (0, 0, 0)),
    'sunset': ((1, .75, .67), (1, .72, .44), (.84, .64, .66), (.86, .76, .84), (.04, .02, .07), (.75, .40, .16)),
    'dusk': ((.62, .57, .80), (.94, .72, .78), (.50, .44, .62), (.74, .72, .84), (.03, .03, .08), (1, .55, .22))}
CLOUD = {  # clouds of rain: their dark side, their light side, the strip above the horizon
    'night': ((.075, .085, .17), (.15, .17, .30), (.24, .27, .43)), 'dawn': ((.40, .40, .52), (.62, .60, .70), (.92, .80, .78)),
    'day': ((.36, .42, .50), (.60, .66, .73), (.88, .90, .90)), 'sunset': ((.36, .31, .44), (.60, .49, .58), (.98, .74, .58)),
    'dusk': ((.19, .18, .33), (.33, .31, .49), (.56, .47, .62))}
DAY = ((0, 'night'), (4.8, 'night'), (5.6, 'dusk'), (6.4, 'dawn'), (7.4, 'dawn'), (9, 'day'), (16, 'day'), (17.7, 'sunset'), (18.5, 'sunset'), (19.3, 'dusk'), (20.3, 'night'), (24, 'night'))
TONES = {  # clouds of the day from dark to light, and the thin veils high above them
    'day': ('7f9fd8 9cb9e7 b7cef1 cfdff7 e4eefb f4f9fe ffffff', 'eef8ff'), 'sunset': ('6a4a8e 8a5a96 b06a96 d8827e f3a481 ffc794 ffe6b4', 'ffc0a0'),
    'dawn': ('8f8cc8 aba0d4 c8b6dc e2c8d6 f4d9d0 fdebdb fffaf0', 'ffeade'), 'dusk': ('2b2a62 343070 453a7e 5d468a 7b5493 9c6496 c07a98', '8a5c98'), 'night': ('16174a 1b1d55 232661 2e336f 414a85 626da6 98a4d2', '4a4a86')}
HAZE = {'day': ('9ccdf0', .20), 'sunset': ('e08e88', .16), 'dawn': ('d9bcd4', .18), 'dusk': ('5a4488', .16), 'night': ('2a2460', .16)}      # what lies between us and the far ones
MIST = {'day': 'e3ecf4', 'sunset': 'eebfa6', 'dawn': 'f4e2dc', 'dusk': '75659c', 'night': '3b4179'}
RAIN = {  # the rain clouds from their dark bellies to their lit heads
    'day': '3d485a 4b586c 5c697d 6f7c90 8691a3 a1abba c2c9d3', 'sunset': '3a3150 4d4060 655071 80637c 9f7885 c4938c e6b79a',
    'dawn': '4f5069 60617b 74738c 8c879e a69fb1 c4b8c2 e2d3d4', 'dusk': '211f3a 2a2846 353254 433e63 544b73 695d85 81709a', 'night': '0d1022 13172d 191e38 212745 2b3254 394267 4e5880'}
ROW = {'dawn': 0, 'day': 1, 'sunset': 2, 'dusk': 3, 'night': 4}


def light(h):
    i = 0
    while i < len(DAY) - 2 and h >= DAY[i + 1][0]:
        i += 1
    (a, A), (b, B) = DAY[i], DAY[i + 1]
    k = (h - a) / (b - a)
    n = A == 'night' or B == 'night'
    row = lambda x: 5 if n and x == 'dusk' else ROW[x]
    mix = lambda T: [[x + (y - x) * k for x, y in zip(v, w)] for v, w in zip(T[A], T[B])]
    return dict(A=A, B=B, cloud=mix(CLOUD), book=int(n), a=row(A), b=row(B), k=k, m=mix(LIGHT), night=(1 - k if A == 'night' else 0) + (k if B == 'night' else 0))


WAY = ((5, -165), (9, -125), (12.3, -80), (14, -55), (15.8, -34), (17, -24), (18.55, -10), (20, -5))      # how far to the left of the place where it sets the sun stands, in degrees: in the morning behind us, at noon on the left, in the evening before us
NOON = (66, 77, 54, 35)      # how high it climbs in each season


def sun(h, season, moon=1.):
    """where the light comes from at an hour: how far the shade of a thing one point high falls (to the right, towards us), how strong it is; where the sun stands in the picture, how bright and how red it is. At night all shade comes from the moon (moon: how full it is)"""
    if light(h)['book']:
        return (-.75, 1.56), .5 * moon * light(h)['night'], (598, 126), 0, 0
    x = (h - 6) / 12.55
    high = NOON[season] * math.sin(math.pi * x) ** 1.25 if 0 < x < 1 else 8.2 * (h - 6) if x <= 0 else 8.2 * (18.55 - h)
    i = next(i for i in range(len(WAY) - 1) if h < WAY[i + 1][0] or i == len(WAY) - 2)
    (a, p), (b, q) = WAY[i], WAY[i + 1]
    w, far = math.radians(p + (q - p) * (h - a) / (b - a)), 1 / math.tan(math.radians(max(high, 9)))
    return (-far * math.sin(w), far * math.cos(w) * .32), min(max((high + .8) / 5, 0), 1), (486 - 62 * (18.55 - h), 236 - 9.5 * high), float(h > 13 and -4 < high < 40), min(max(1 - high / 21, 0), 1)


def mist_tone(v):
    """the colour of the mist in the light v of an hour"""
    rgb = lambda h: [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x + (y - x) * v['k'] for x, y in zip(rgb(MIST[v['A']]), rgb(MIST[v['B']]))]


def storm_tones(v):
    """the colours of a rain front in the light v of an hour: seven for the near bank, seven for the far one (there lies more air before it), the air under it"""
    rgb = lambda h: [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    near = [[x + (y - x) * v['k'] for x, y in zip(rgb(p), rgb(q))] for p, q in zip(RAIN[v['A']].split(), RAIN[v['B']].split())]
    air = [p * .45 + q * .55 for p, q in zip(v['cloud'][1], v['cloud'][2])]
    return near + [[x + (y - x) * .34 for x, y in zip(c, air)] for c in near] + [air, v['cloud'][2]]


def tones(name):
    """the fifteen colours of the clouds in one light: seven for the far ones, seven for the near ones, one for the veils"""
    rgb = lambda h: [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    (row, veil), (air, k) = TONES[name], HAZE[name]
    near = [rgb(h) for h in row.split()]
    return [[x + (y - x) * k for x, y in zip(c, rgb(air))] for c in near] + near + [rgb(veil)]


def between(h0, h1):
    """the light on the clouds of a book from one hour to another: the two lights between which it changes, and how far at its beginning and at its end"""
    def at(h):
        i = next(i for i in range(len(DAY) - 1) if h < DAY[i + 1][0] or i == len(DAY) - 2)
        return DAY[i][1], DAY[i + 1][1], (h - DAY[i][0]) / (DAY[i + 1][0] - DAY[i][0])
    (A, B, k), (C, D, m) = at(h0), at(h1)
    if A == B and C == D:
        return A, None, 0, 0
    if A == B:
        return C, D, 0, m
    return A, B, k, m if (A, B) == (C, D) else 1


PHASES = dict(M=(4.8, 9), D=(9, 16), E=(16, 20.3), N=(20.3, 28.8))
HOURS = 'MENNMENMDENMDENMDENMDENN'      # a day in the valley lasts four hours: for each hour of the clock on the wall the morning, the day, the evening or the night. Late at night there is no bright noon, the night lasts twice as long instead


def quick(h):
    """the hour in the valley when the clock on the wall says h"""
    i, u = int(h) % 24, h % 1
    p, (a, b) = HOURS[i], PHASES[HOURS[i]]
    if p == 'N' and HOURS[i - 1] == 'N':
        u = .5 + u / 2
    elif p == 'N' and HOURS[(i + 1) % 24] == 'N':
        u /= 2
    return (a + (b - a) * u) % 24
