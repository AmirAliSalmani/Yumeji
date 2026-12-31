# layout.py  where things lie in the book. Numbers of 24 bits; one point of the picture is one number. Three parts, all with widths that are powers of two, so that finding a place costs next to nothing:
# the main part (512 wide, left in the bottom strip): the painting, the timetable, lists; it goes on in the right strip above (256 wide) with the drawings. The clouds of the day fill it from its end
# small tables (64 wide, in the corner): colours, the mill, the shore, the moon, the blades. In the data they come after the main part, in the painting programs they are counted from 0
PR, PB, BW = 264, 224, 576                 # free strip on the right, at the bottom, width of the book
MAIN, SIDE, UP = 512, 64, 256
ROWS = 690                                 # its height: what the smallest window (with tabs) still shows
LOW = PB * MAIN                            # so many numbers lie in the bottom strip
ROOM = LOW + (ROWS - PB) * UP              # and so many in both together
TABS = PB * SIDE
NBR, OUTFITS, REC = 256, 4, 10             # breaths (1.6 s) and choices of clothes that fit into one book, numbers for one breath
MAINS = [('PAINT', 214 * 384), ('BREATHS', NBR * REC), ('LEAVES', 6000), ('SKYMAP', 987), ('BLOCKS', 0)]
TABLES = [('HEAD', 64), ('PAL', 512), ('HPAL', 128), ('SHORE', 640), ('MOON', 729), ('MPAL', 64 + 192 * OUTFITS), ('BLADE', 224), ('RIDGE', 640), ('STORM', 32), ('HOUSE', 25 * 70), ('WHEEL', 12 * 40 * 16), ('DUSK', 64)]
L = {}
for parts, at in ((MAINS, 0), (TABLES, ROOM)):
    for name, size in parts:
        L[name] = at
        at += size
assert at <= ROOM + TABS
for_programs = lambda: dict(LOW=LOW, ROOM=ROOM, **{n: L[n] - (ROOM if L[n] >= ROOM else 0) for n in L})
