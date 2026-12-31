# codes.py   the codes of the tip jar. Nobody can read them with bare eyes, so nobody would notice a swapped one.
# This draws the code of every address itself and compares it with the pictures, point by point. tests/try.py asks for it.
# All three are codes of version 4 with error correction M (ISO 18004): 33 x 33 points, two blocks of 32 bytes, each guarded by 18 more.
import os
import re
import struct
import zlib

SIZE, EDGE = 33, 4      # points of a code, and of the bright edge around it
MASKS = [lambda r, c: (r + c) % 2, lambda r, c: r % 2, lambda r, c: c % 3, lambda r, c: (r + c) % 3,
         lambda r, c: (r // 2 + c // 3) % 2, lambda r, c: r * c % 2 + r * c % 3,
         lambda r, c: (r * c % 2 + r * c % 3) % 2, lambda r, c: ((r + c) % 2 + r * c % 3) % 2]


def times(a, b):      # in the field of 256 numbers
    out = 0
    while b:
        out ^= a * (b & 1)
        a, b = a << 1 ^ (0x11d if a & 128 else 0), b >> 1
    return out


def guard(block):      # the 18 bytes that guard a block
    root, poly = 1, [1]
    for _ in range(18):
        poly = [a ^ times(b, root) for a, b in zip(poly + [0], [0] + poly)]
        root = times(root, 2)
    rest = block + [0] * 18
    for i in range(len(block)):
        lead = rest[i]
        for k, p in enumerate(poly):
            rest[i + k] ^= times(p, lead)
    return rest[-18:]


def code(text, mask):      # the code that says this text: (row, column) -> is the point dark?
    n, dark = SIZE, {}
    for top, left in (0, 0), (0, n - 7), (n - 7, 0):      # the three big corners, each with a bright line around it
        for r in range(-1, 8):
            for c in range(-1, 8):
                if 0 <= top + r < n and 0 <= left + c < n:
                    dark[top + r, left + c] = max(abs(r - 3), abs(c - 3)) in (0, 1, 3)
    for r in range(-2, 3):      # the small corner
        for c in range(-2, 3):
            dark[n - 7 + r, n - 7 + c] = max(abs(r), abs(c)) != 1
    for i in range(8, n - 8):      # the two dotted lines
        dark[6, i] = dark[i, 6] = i % 2 == 0
    rest = mask << 10
    for i in range(14, 9, -1):
        rest ^= 0x537 << i - 10 if rest >> i & 1 else 0
    form = f'{(mask << 10 | rest) ^ 0x5412:015b}'      # which mask it is, written twice
    once = [(8, c) for c in (0, 1, 2, 3, 4, 5, 7, 8)] + [(r, 8) for r in (7, 5, 4, 3, 2, 1, 0)]
    twice = [(n - 1 - i, 8) for i in range(7)] + [(8, n - 8 + i) for i in range(8)]
    dark.update({place: bit == '1' for places in (once, twice) for place, bit in zip(places, form)})
    dark[n - 8, 8] = True
    said = text.encode()
    bits = '0100' + ''.join(f'{b:08b}' for b in bytes([len(said)]) + said) + '0000'
    data = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    data += [(0xec, 0x11)[i % 2] for i in range(64 - len(data))]
    blocks = data[:32], data[32:]
    woven = [b for pair in zip(*blocks) for b in pair] + [b for pair in zip(*map(guard, blocks)) for b in pair]
    flow = iter(''.join(f'{b:08b}' for b in woven) + '0' * 7)
    up, c = True, n - 1
    while c > 0:      # up and down in double columns, from the right to the left
        c -= c == 6
        for r in range(n - 1, -1, -1) if up else range(n):
            for x in (c, c - 1):
                if (r, x) not in dark:
                    dark[r, x] = (next(flow) == '1') != (MASKS[mask](r, x) == 0)
        up, c = not up, c - 2
    return dark


def drawn(path):      # the points of an SVG picture that holds one card with one code, and nothing else
    k = SIZE + 2 * EDGE
    card = rf'<svg xmlns="http://www\.w3\.org/2000/svg" viewBox="0 0 {k} {k}" width="{4 * k}" height="{4 * k}"><rect width="{k}" height="{k}" rx="1\.5" fill="#fbeadd"/>'
    ink = r'<path fill="#[0-7][0-9a-f][0-7][0-9a-f][0-7][0-9a-f]" shape-rendering="crispEdges" d="((?:M\d+ \d+h\d+v1h-\d+z)+)"/></svg>\s*'
    with open(path, encoding='utf-8') as f:
        lines = re.fullmatch(card + ink, f.read())
    if not lines:
        return None
    dark = {(int(y) - EDGE, int(x) - EDGE + i) for x, y, w in re.findall(r'M(\d+) (\d+)h(\d+)', lines[1]) for i in range(int(w))}
    return {(r, c): (r, c) in dark for r in range(SIZE) for c in range(SIZE)} if all(0 <= r < SIZE and 0 <= c < SIZE for r, c in dark) else None


def painted(path, left, top, size):      # the points of a code in our PNG picture, where every point is size x size dots of one colour
    with open(path, 'rb') as f:
        raw = f.read()
    at, parts = 8, {}
    while at < len(raw):
        long, kind = struct.unpack('>I4s', raw[at:at + 8])
        parts[kind] = parts.get(kind, b'') + raw[at + 8:at + 8 + long]
        at += long + 12
    wide, high, *form = struct.unpack('>IIBBBBB', parts[b'IHDR'])
    dots, tones = zlib.decompress(parts[b'IDAT']), parts.get(b'PLTE', b'')
    if form != [8, 3, 0, 0, 0] or any(dots[::wide + 1]):      # numbers of a palette, line after line, as they are
        return None
    points = {}
    for r in range(SIZE):
        for c in range(SIZE):
            here = {dots[(top + r * size + y) * (wide + 1) + 1 + left + c * size + x] for y in range(size) for x in range(size)}
            points[r, c] = sum(tones[3 * here.copy().pop():][:3]) < 384 if len(here) == 1 else None
    return points


def wrong(top, addresses):      # the pictures that say something else than the addresses under them
    three = os.path.join(top, 'docs/pictures/coins.png')
    right = [[code(text, mask) for mask in range(8)] for text in addresses]      # whichever mask its maker chose
    pictures = [(f'docs/coins/{name}.svg', drawn(os.path.join(top, f'docs/coins/{name}.svg'))) for name in ('bitcoin', 'ethereum', 'solana')]
    pictures += [(f'docs/pictures/coins.png, number {q + 1}', painted(three, 432 * q + 32, 184, 8)) for q in range(3)]
    return [name for (name, points), codes in zip(pictures, right * 2) if points not in codes]
