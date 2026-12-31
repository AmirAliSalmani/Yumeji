# keeper.py GHOSTTY_PID SHELL_PID   looks after the valley behind the terminal. It lets the director play ahead, writes what will happen into a book (a picture in memory) and hands it
# to the terminal, always in a moment in which nobody types. It answers the commands, sleeps nearly all the time, and goes when the last window is closed. Only the standard library
import calendar
import fcntl
import json
import math
import os
import pickle
import random
import select
import signal
import socket
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from book import Book, Shelf, png      # noqa: E402
from clouds import Clouds      # noqa: E402
from light import HOURS, between, light, quick      # noqa: E402
from valley import DIS, HERS, PASS, REST, STORY, WET, SNOWY, Valley, bare, dark, NEVER      # noqa: E402
import words      # noqa: E402

BREATH, LONGEST = 1.6, 240      # seconds, breaths in one book
SOON = 40      # so many seconds before the end of a book the next one is wanted while somebody works
FAR = 1e12
boot = lambda: time.clock_gettime(time.CLOCK_BOOTTIME)
SPRING, SUMMER, AUTUMN, WINTER = range(4)
START = dict(rain=0, weather='', neko=1, sparkle=1, focus=0, mode='night', calm=0, clock='quick', news=1)      # what you have chosen with the command yumeji
NOTES, WEEK = os.path.expanduser('~/.local/share/yumeji'), 7 * 86400


class Reel:
    """plays the director ahead and remembers every step, so that time can be turned back to this very moment when somebody has a wish"""
    SHARED = ('acts', 'films', 'cats', 'heard', 'ways')

    def __init__(self, valley, guests, first, hour, today=None):
        self.v, self.guests, self.n, self.hour, self.today = valley, guests, first, hour, today or (lambda n: 0)      # n: the breath that comes next; hour, today: give the hour and the day of a breath
        self.tape, self.before, self.wishes, self.done = {}, {}, [], []

    def play(self, upto):
        while self.n < upto:
            n, v, ticks = self.n, self.v, []
            self.before[n] = pickle.dumps({k: x for k, x in v.__dict__.items() if k not in self.SHARED}, 5)
            v.hour, v.today = self.hour(n), self.today(n)
            for i in range(n * 24, n * 24 + 24):
                v.now = i / 15
                while self.wishes and self.wishes[0][0] <= i:
                    w = self.wishes.pop(0)
                    self.done.append(w)
                    w[1](v)
                ticks.append(self._tick(v, i / 15))
            self.tape[n] = ticks
            self.n += 1
            for old in (self.tape, self.before):
                old.pop(n - LONGEST - 90, None)

    def _tick(self, v, t):
        x = v.step(t)
        v.startled()
        x['p'], x['guest'] = v.pass_ and dict(v.pass_), self.guests.at(t, v)
        x['idle'] = not (v.act or v.fade or v.soon or v.todo)
        return x

    def state(self, n):
        return pickle.loads(self.before[n])

    def back(self, tick):
        """turns back to the breath in which this tick lies"""
        n = tick // 24
        if n >= self.n:
            self.play(n + 1)
        self.v.__dict__.update(self.state(n))
        self.wishes = [w for w in self.done + self.wishes if n * 24 <= w[0] <= tick]
        self.done = [w for w in self.done if w[0] < n * 24][-4:]
        for m in range(n, self.n):
            self.tape.pop(m, None)
            self.before.pop(m, None)
        self.n = n

    def wish(self, tick, what):
        self.back(tick)
        self.wishes.append((tick, what))

    def calm(self, n):
        """can they stand still when breath n begins? 0: in the middle of a movement, 1: something is still in the air, 2: all is quiet"""
        s, x, y, t = self.state(n), self.tape[n][0], self.tape[n - 1][-1], n * BREATH
        if x['fd'] < 1 or s['fade'] or x['i'] >= 0 and x['f'] in self.v.acts and x['f'] == y['f'] and abs(x['i'] - y['i']) < 3:
            return 0
        return 1 if s['k']['act'] or s['gusts'] and t < s['gusts'][-1]['a'] + 8 or s['pass_'] and t < s['pass_']['a'] + PASS[s['pass_']['n']] else 2

    def rest(self, n):
        """two breaths in which nothing happens but breathing, beginning with breath n: what the terminal shows when its book is over"""
        s = self.state(n)
        v = Valley.__new__(Valley)
        v.__dict__.update({k: self.v.__dict__[k] for k in self.SHARED}, **s)
        v.heard = lambda *a: None
        place = v.hub()
        if v.act or v.fade:
            v.fade = v.soon = None
            v.stage(place, n * BREATH, True)
        v.auto, v.todo, v.soon, v.pass_, v.asked, v.gusts = 0, [], None, None, '', []
        v.gustAt = v.ideaAt = v.catAt = v.storyAt = v.passAt = FAR
        v.k.update(act='', g=None, list=[])
        v.rain = 0 if not WET(place) else v.rain
        out = []
        for b in (n, n + 1):
            row = []
            for i in range(b * 24, b * 24 + 24):
                X, c = v.shown(i / 15), v.catShown(i / 15)
                last = self.tape[n - 1][-1] if n - 1 in self.tape else self.tape[n][0]
                row.append(dict(last, f=v.name, i=X[1] if X else -1, row=last['row'] or 1, fd=1, cat=(c[0], v.dx, 0, -1, v.dx) if c else None, g=-99, p=None, guest=None))
            out.append(row)
        return out


class Keeper:
    def __init__(self, folder, run, state):
        self.folder, self.run, self.statefile = folder, run, state
        self.shelf = Shelf(folder + '/data')
        self.sky = Clouds(folder + '/data')
        self.cast = json.load(open(folder + '/data/cast.json'))
        self.pids, self.ttys, self.used = set(), set(), {}
        self.set, self.jobs = dict(START), []
        try:
            self.set.update(json.load(open(state)))
        except (OSError, ValueError):
            pass
        self.desk, self.size, self.sharp, self.tight = 0, 1, 1, False      # when the settings of the desktop were changed last, how large it shows its letters, how sharp its screen is; tight: the open windows leave too little room
        self.asker, self.ask = None, self.next_ask()
        self.measure()
        self.dream = None      # a scene that belongs to another season, hour or day: (season, hour, day) until it is over
        self.anchor, self.shift, self.wind = int(boot() * 16) - 48 * 16, 0, 0
        self.begin_(self.now())
        self.begin = self.end = self.anew = self.open = self.close = 0      # first breath of the book in the terminal, the breath with which it is over, the first one in it that the director wrote (before that they still rest); the ticks at which the valley opens and closes
        self.page, self.loose = 0, False      # loose: the book ends in the middle of a movement
        self.last = {}
        self.sleepy = True      # nobody looks at the terminal

    def measure(self):
        """has the desktop another size for its letters? New windows get the free strips that belong to it. If those of the open windows have become too narrow, words would lie on the picture: then only the words are shown until all windows were closed once"""
        try:
            desk = os.stat(words.CONF + '/dconf/user').st_mtime
        except OSError:
            desk = 1
        if desk != self.desk:
            self.desk, size, self.sharp = desk, words.size(), words.sharp()
            if size != self.size or not self.pids:
                self.size = size
                if words.save(self):
                    self.tight = True
                    return True
        return False

    # ---- time, season, light
    def now(self):
        """seconds on the clock of the valley"""
        return boot() - self.anchor / 16

    def clock(self, t=None):
        """the hour in the valley, the season, and which day of the valley it is. A day there lasts four hours, unless you want the time of your own clock"""
        x = time.localtime(t)
        h, n, i = x.tm_hour + x.tm_min / 60 + x.tm_sec / 3600, x.tm_year * 366 + x.tm_yday, x.tm_hour
        if self.set['clock'] == 'quick':
            while HOURS[i] != 'M':      # it begins with the morning
                i -= 1
            h, n = quick(h), n * 24 + i
        return h, x.tm_mon % 12 // 3, n

    def season(self):
        if self.dream:
            return self.dream[0]
        w = self.set['weather']
        return dict(snow=WINTER, sakura=SPRING, fireflies=SUMMER).get(w, (self.clock()[1] + 3) % 4)

    def hour(self, n=None):
        """the hour of a breath (on the clock of the terminal)"""
        if self.dream and self.dream[1] is not None:
            return self.dream[1]
        return self.when(self.wall(n))[1]

    def wall(self, n=None):
        """what the clock on the wall says at a breath"""
        return time.time() + (n * BREATH - self.now() if n is not None else 0)

    def when(self, t):
        """the day and the hour of the valley at a moment of the clock on the wall"""
        h, _, n = self.clock(t)
        n = n if not self.dream or self.dream[2] is None else self.dream[2]
        if self.dream and self.dream[1] is not None:
            h = self.dream[1]
        elif self.set['mode'] == 'day':      # dark letters on light: the sun does not go down
            h = max(9, min(16, h))
        elif self.set['weather'] == 'fireflies' and not dark(h):
            h = 21.6
        return n, h

    @staticmethod
    def moon():
        """days since the last new moon"""
        return ((time.time() - calendar.timegm((2000, 1, 6, 18, 14, 0))) / 86400) % 29.530588

    # ---- the director
    def begin_(self, t):
        """everybody finds their place: depending on the hour they are at home, or he stands there alone, or both"""
        n = math.floor(t / BREATH) - 9
        s, h = self.season(), self.hour()
        v = Valley(self.cast, self.shelf.films, s, h, n * BREATH, 0)
        v.was, v.rain, v.phase = n * BREATH - .1, self.set['rain'], self.moon()
        v.wet = v.pour = v.rain
        v.snow = 0 if self.set['weather'] == 'nosnow' else 1
        v.wear = random.randrange(20)
        v.nocat = [FAR, FAR] if self.set['neko'] else [-FAR, FAR]
        c = '_snow' if s == WINTER else ''
        asleep = h >= 23.5 or h < 5.2
        places = ['away'] if asleep else ['alone', 'alone', 'hands', 'hands', 'away'] if s == WINTER else ['alone', 'alone_sit', 'hands', 'sit', 'away']
        if 20 <= h < 23.5 and not v.rain:      # under the lantern, more often than not
            places += ['tea' + c] * len(places)
        v.today = self.when(self.wall())[0]
        hers = {v.film(x).to_: STORY[y]['do'][i + 1:] for y in HERS if v.fits(y) and self.set['neko'] for i, x in enumerate(STORY[y]['do'][:2]) if i}      # or she is there without him
        places += random.sample(list(hers), min(1, len(hers)))
        place = random.choice(places)
        if v.rain and place != 'away':
            place = ('alone' if place.startswith('alone') else 'hands') + '_rain'
        v.stage(place if place in ('away', 'sit', 'alone_sit') or place.startswith(('tea', 'she_')) else place + c, n * BREATH, True)
        v.todo = [dict(x) if isinstance(x, dict) else x for x in hers.get(place, [])]
        v.lampAt = t + 8000 if place.startswith('tea') else v.lampAt
        v.settled()
        v.storyAt = t + (60 if place == 'away' else 240) + random.random() * 240
        v.passAt = t + 40 + 140 * random.random()
        v.turn = random.randrange(1000)
        self.reel = Reel(v, self.shelf.guests, n, lambda m: self.hour(m + self.shift), lambda m: self.when(self.wall(m + self.shift))[0])
        if asleep:      # they come out at dawn, or after twenty minutes
            v.storyAt = t + 60 * next((m for m in range(1, 20) if 5.2 <= self.when(time.time() + m * 60)[1] < 20), 20)

    # ---- binding a book and handing it over
    def turn_page(self, margin=.13, what=None, hard=False):
        """a new book that begins with this very breath. what: somebody has a wish, it comes true at once; hard: the lid is closed, so nobody sees how they get to another place"""
        if not hard:      # behind the lid nobody sees them dissolve, and the lid opens at a fixed moment
            self.steady()
        t, r = self.now() + margin, self.reel
        b = math.floor(t / BREATH)
        fresh, over = max(b, self.anew), max(self.end, self.anew)      # fresh: the first breath that the director writes
        if self.end and b >= self.end:      # the last book is over, the terminal rests, and the director has stood still since then. They go on with the next breath but one at the latest
            pause = max(0, (b + (0 if hard else 2) - over) // 2 * 2)
            fresh = over + pause
            self.shift += pause
            self.wind += .07 * BREATH * pause if pause < 4000 else 0      # after hours of sleep nobody knows any more where the clouds were
            if not hard:
                r.wish((fresh - self.shift) * 24, lambda v: v.settle(pause * BREATH))
        if hard:
            fresh = b
        if what:
            r.wish((fresh - self.shift) * 24 if fresh > b else math.floor((t + .05) * 15) - self.shift * 24, what)
        d = b - self.shift
        season, h0, far = self.season(), self.hour(b), LONGEST
        night = light(h0)['book']
        while far > 1 and light(self.hour(b + far))['book'] != night:      # the painting for the day and the one for the night never lie in the same book
            far -= 1
        h1 = self.hour(b + far)
        if (h1 - h0) % 24 > 1 or light(h1)['book'] != night:      # even a page of one single breath keeps to its painting
            h1 = h0
        r.play(d + 3)
        first = max(d - 8, min(r.tape))      # the smoke needs to know the wind of the last twelve seconds
        wall, (A, C, k0, k1) = time.time() - self.now(), between(h0, h1)
        sky = self.sky.strips(wall + (b - (d - first)) * BREATH, wall + (b + far) * BREATH, self.when, A, C)
        B = Book(self.shelf, season, night, b - (d - first), self.shift, (*sky, A, C, k0, k1))
        B.phase = self.moon()
        still = r.rest(fresh - self.shift) if fresh > b else None
        new = next((x['p'] for x in (r.tape[d + 1][0], *reversed(r.tape[d])) if x['p']), None)      # a book holds one visitor. When somebody calls the next one just as the last one has gone, only the new one gets in

        def put(n, k, blank=False):
            r.play(n + 2)
            T = r.tape[n]
            if still and n + self.shift < fresh:
                T = still[n + self.shift + fresh & 1]
            if new and n <= d:
                T = [x if not x['p'] or x['p']['a'] == new['a'] else dict(x, guest=None) for x in T]
            return B.add([dict(T[0], X=r.tape[n][0]['X'] + self.wind)] + T[1:], r.tape[n + 1][:4], k, blank)
        for n in range(first, d):
            put(n, 0, n < d - 1)      # the breath before is complete, too: the clock of a window may be a moment behind
        lead, n, marks = len(B.records), 0, []
        while n < LONGEST and n <= far:
            marks.append(B._mark())
            if not put(d + n, min(1, n / far)):
                break
            n += 1
        while True:
            good = {e: r.calm(d + e) for e in range(n, int(n * .75), -1) if b + e > fresh}
            end = next((e for e, k in good.items() if k == 2), None) or next((e for e, k in good.items() if k), n)
            self.loose = not good.get(end, 1)
            rest = self.lay_down(B, d + end, lead + end - 1, self.loose)
            if rest or n < 2:
                break
            n -= 1 if n < 8 else 2      # the resting place must fit into the book, too
            B._undo(marks[n])
            del B.records[lead + n:]
        rest = rest or [B.records[lead + end - 1][0]] * 2
        if b + end & 1:
            rest = rest[::-1]      # the first one for the breaths with an even number
        data = B.bind(rest[0], self.anchor, self.open, h0, h1, self.close, rest[1], lead + end)
        self.page ^= 1
        png(data, f'{self.run}/{"ab"[self.page]}.png', bytes.fromhex(words.THEMES[self.set['mode']]['background'][1:]))      # its empty part lies behind your words and has the colour of the terminal
        self.begin, self.end, self.anew = b, b + end, fresh
        self.needs = '+'.join(x for x in ('rain', 'train', 'fly', 'swarm', 'fire') if x in B.needs) or 'slim'
        self.light = light(h1)
        self.show(season)

    def steady(self):
        """in the last breath of a book they may be dissolving: whatever is wanted waits until that is over"""
        left = self.end * BREATH - self.now()
        if self.loose and 0 < left < BREATH + .2:
            time.sleep(left)
        if self.end and self.now() > 12 * 3600:      # the laptop has slept for a night, or somebody has looked for half a day without a pause
            self.wind_up(True)

    def lay_down(self, B, n, last, loose):
        """what the terminal shows when the book is over and nobody has turned the page, because somebody types: two breaths. In the middle of a movement they dissolve, and rest where it would have led them"""
        R, mark = self.reel.rest(n), B._mark()
        rest = [B.rest(x) for x in R]
        if None not in rest and loose:
            T, S = self.reel.tape[n - 1], R[1]      # the breath before the end belongs to the second one
            p = B.rest([dict(T[i], fd=1 - (i + 1) / 7) for i in range(6)] + [dict(S[i], fd=min(1, (i - 5) / 6)) for i in range(6, 24)])
            rest.append(p)
            if p is not None:
                B.records[last][0], B.records[last][6] = p, (0, 255, 0)
        if None in rest:
            B._undo(mark)
            return None
        return rest[:2]

    def show(self, season):
        s = self.set
        snow = season == WINTER and s['weather'] != 'nosnow'
        top = ('day' if s['mode'] == 'day' else 'night') + ('-snow' if snow else '') + ('-focus' if s['focus'] else '') + ('-stars' if s['sparkle'] else '')
        text = 'custom-shader-animation = false\n' if s['calm'] or self.tight else f'custom-shader =\nbackground-image = {self.run}/{"ab"[self.page]}.png\ncustom-shader = {self.folder}/paint/{season}-{self.needs}.glsl\ncustom-shader = {self.folder}/paint/{top}.glsl\n'
        with open(self.run + '/now.conf.new', 'w') as f:
            f.write(text)
        os.replace(self.run + '/now.conf.new', self.run + '/now.conf')
        self.call(signal.SIGUSR2)

    def call(self, sig):
        for p in list(self.pids):
            try:
                with open(f'/proc/{p}/status') as f:      # never to a program that does not listen for it: it would end
                    heard = next(int(x.split()[1], 16) for x in f if x.startswith('SigCgt'))
                if heard >> (sig - 1) & 1:
                    os.kill(p, sig)
            except (OSError, StopIteration):
                self.pids.discard(p)
                self.used.pop(p, None)

    # ---- is somebody there?
    def looked_at(self):
        """a window that is being looked at moves, so its program works; behind another window it stands still"""
        busy, t = 0, time.monotonic()
        for p in list(self.pids):
            try:
                with open(f'/proc/{p}/stat') as f:
                    x = f.read().rsplit(')', 1)[1].split()
                if x[0] == 'Z':
                    raise OSError
            except OSError:
                self.pids.discard(p)
                self.used.pop(p, None)
                continue
            c, (c0, t0, was) = int(x[11]) + int(x[12]), self.used.get(p, (0, 0, True))
            if t - t0 > .7:
                was = (c - c0) / (t - t0) >= 2.0      # hundredths of a second per second
                self.used[p] = c, t, was
            busy |= was
        return bool(busy)

    def typed(self):
        """when somebody last typed something. The kernel notes it to within eight seconds"""
        last = 0
        for tty in list(self.ttys):
            try:
                last = max(last, os.stat(tty).st_atime)
            except OSError:
                self.ttys.discard(tty)
        return last

    def typing(self):
        """has somebody typed during the last moment?"""
        return time.time() < (int(self.typed()) // 8 + 1) * 8 + .4

    def soon(self):
        """so many seconds before the end of a book the next one is wanted: early while somebody works, because it has to wait for a moment in which nobody types; late if nobody has typed for a while.
        The fewer pages are turned, the better: every time the terminal needs a moment for it"""
        whole = BREATH * (self.end - self.begin)
        return min(SOON, .4 * whole) if time.time() - self.typed() < 45 else min(12, .25 * whole)

    # ---- what happens by itself. Gives the seconds until the next look
    def look(self):
        if self.measure():
            self.hide()
        if time.time() > self.ask:
            self.news()
        if self.asker and self.asker.poll() is not None:
            self.asker = None
        if self.set['calm'] or self.tight:
            return 3 if self.looked_at() or self.pids else 0      # is the terminal still there?
        seen, left = self.looked_at(), self.end * BREATH - self.now()
        if not self.pids:      # the last window is closed
            return 0
        if not seen:
            self.sleepy = True
            x = light(self.hour())
            if self.now() > 4 * 3600:
                self.wind_up()
                self.turn_page()
            elif left < 0 and (x['book'] != self.light['book'] or max(abs(p - q) for a, b in zip(x['m'], self.light['m']) for p, q in zip(a, b)) > .10):
                self.turn_page()      # it has become evening meanwhile
            return 1.2
        self.sleepy = False
        soon = self.soon()
        if (self.dream and self.over() or self.dream is None and self.season() != self.reel.v.season) and not self.typing():      # the called scene is over, or it is the first of March
            self.blink(self.wake)
            return 1
        if self.loose and -.1 < left < BREATH + .2:      # they are just dissolving
            return left + .3
        if left < soon and not self.typing():
            self.turn_page()
            soon, left = self.soon(), self.end * BREATH - self.now()
        return max(.8, min(4, left - soon))

    def wake(self):
        self.dream = None

    @staticmethod
    def next_ask():
        """when to look for a newer Yumeji again: a week after the last time"""
        try:
            with open(NOTES + '/news.json') as f:
                return json.load(f)['looked'] + WEEK
        except (OSError, ValueError, KeyError, TypeError):
            return time.time() + WEEK

    def news(self):
        """another small program looks (news.py), so that nobody here has to wait for the net. If it finds none, it tries again tomorrow"""
        self.ask = time.time() + 86400
        if self.set.get('news') and not self.asker:
            import subprocess
            self.asker = subprocess.Popen([sys.executable, '-IS', self.folder + '/news.py'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)

    def wind_up(self, seen=False):
        """after some hours the clock gets a new beginning, or its fractions would become too coarse. If possible while nobody looks. The way of the wind is counted anew, too, before the number becomes too large for the book"""
        n = (math.floor(self.now() / BREATH) - 40) // 10 * 10      # ten breaths are 256 sixteenths of a second
        self.anchor += n // 10 * 256
        self.shift -= n
        self.end -= n
        self.begin -= n
        self.anew -= n
        self.open = 0
        far = self.reel.tape[self.reel.n - 1][-1]['X']
        if far + self.wind > (12000 if seen else 1000):
            self.wind = 200 - far

    def over(self):
        """is the called scene over, and has there been a moment of quiet after it?"""
        d = min(math.floor(self.now() / BREATH), self.end - 1) - self.shift      # while the terminal rests, the director stands still
        return all(x['idle'] and not x['p'] and x.get('bow', 0) < .15 for m in range(d - 4, d + 1) for x in self.reel.tape.get(m, ({'idle': True, 'p': None},)))

    # ---- wishes
    def wish(self, what):
        self.turn_page(what=what)

    def blink(self, change=None, place=None, L=(), then=None):
        """the valley closes and opens again like an eye. Behind the lid it is another season or another hour (change), and everybody finds their place"""
        self.steady()
        self.close = math.floor((self.now() + .62) * 15)
        self.turn_page(.1)
        time.sleep(max(0, self.close / 15 - self.now() + .02))
        if change:
            change()
        self.close, self.open = 0, math.floor((self.now() + .2) * 15)
        season, h, rain, snow = self.season(), self.hour(), self.set['rain'], 0 if self.set['weather'] == 'nosnow' else 1      # as it is now: this moment may be played again after the next wish

        def cut(v):
            c, old = '_snow' if season == WINTER else '', v.hub()
            v.season, v.hour, v.cap, v.fur, v.snow, v.rain = season, h, 0, 0, snow, rain
            v.wear += 1
            to = place or ('away' if old == 'away' else ('alone' if v.alone(old) else 'hands') + ('_rain' if v.rain else '') + c)
            wet = v.rain and (WET(to) or to == 'away' and not any(isinstance(x, str) and not x.endswith(('_wet', '_wet_snow')) for x in L))
            v.dry, v.wet, v.pour, v.pass_, v.asked, v.arc, v.arch = int(bool(v.rain and not wet)), int(bool(wet)), int(bool(wet)), None, '', 0, 0
            at = v.storyAt
            v.cut(to, list(L))
            if to == old == 'away' and not L:      # whoever wanted to come out soon still does
                v.storyAt = min(v.storyAt, max(at, v.now + 15))
            v.settled()
            if then:
                then(v)
        self.turn_page(.04, cut, True)

    def fresh(self):
        """it begins anew: somewhere in the valley, and the picture opens like an eye"""
        self.dream, self.end, self.anew, self.loose = None, 0, 0, False
        self.anchor, self.shift, self.wind = int(boot() * 16) - 48 * 16, 0, 0
        self.begin_(self.now())
        self.close, self.open = 0, math.floor((self.now() + .15) * 15)
        self.turn_page()

    def hide(self):
        """the command calm: only your words on their own background"""
        self.dream, self.end, self.anew, self.loose = None, 0, 0, False
        self.show(self.reel.v.season)

    # ---- the door: commands come in, an answer goes out
    def hello(self, pid, shell):
        """a new window. pid: its Ghostty; shell: the number of the shell in it, or its terminal (/dev/pts/...) if that is known already"""
        if words.before(pid):      # a Ghostty from the time before the installation has no free strips: it stays as it is
            return
        try:
            tty = os.readlink(f'/proc/{shell}/fd/0') if shell.isdigit() else shell
            if tty.startswith('/dev/pts/'):
                self.ttys.add(tty)
        except OSError:
            pass
        new = pid not in self.pids
        self.pids.add(pid)
        if self.set['calm'] or self.tight:
            return self.hide() if new else None
        if not self.end:
            self.fresh()
        elif new or self.sleepy:
            self.turn_page()

    def answer(self, line):
        what, *w = line.split() or ['']
        if what == 'hello':
            self.jobs.append(lambda: self.hello(int(w[0]), w[1]))
            return ''
        if what == 'leave':      # a newer keeper takes over: it wants to know the windows
            self.jobs.append(sys.exit)
            return json.dumps([[p, t] for p in self.pids for t in sorted(self.ttys) or ['']])
        said = words.answer(self, w)
        if self.tight:      # settings are kept for later, a scene has to wait
            self.jobs.clear()
            said = words.FLOWER + words.TIGHT if words.is_scene(w) else said + words.TIGHT
        return said

    def work(self):
        while self.jobs:
            self.jobs.pop(0)()


def main():
    folder, run = HERE, (os.environ.get('XDG_RUNTIME_DIR') or f'/run/user/{os.getuid()}') + '/yumeji'
    os.chdir('/')
    os.makedirs(run, mode=0o700, exist_ok=True)
    path, hello = run + '/door', ' '.join(['hello', *sys.argv[1:3]])
    lock = os.open(run + '/lock', os.O_CREAT | os.O_RDWR | os.O_CLOEXEC, 0o600)
    for _ in range(40):
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            break
        except OSError:      # another keeper is there already: it only has to know about the new window
            try:
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
                    s.connect(path)
                    s.sendall(hello.encode())
                return
            except OSError:
                time.sleep(.05)
    else:
        return
    os.ftruncate(lock, 0)
    os.write(lock, str(os.getpid()).encode())
    door = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    if os.path.exists(path):
        os.unlink(path)
    door.bind(path)
    door.listen(8)
    os.nice(5)
    signal.signal(signal.SIGTERM, lambda *a: sys.exit())
    k = Keeper(folder, run, words.CONF + '/yumeji.json')
    try:
        try:
            k.hello(int(sys.argv[1]), sys.argv[2])
        except Exception as e:
            note(run, e)
        while k.pids:
            try:
                wait = k.look()
            except Exception as e:      # the valley stands still rather than disturb anybody
                note(run, e)
                wait = 5
            if not select.select([door], [], [], wait)[0]:
                continue
            c, _ = door.accept()
            try:
                with c:
                    c.settimeout(1)
                    said = k.answer(c.recv(400).decode(errors='replace')).encode()
                    try:
                        c.sendall(said)
                    except OSError:      # a new window does not wait for an answer
                        pass
                k.work()
            except Exception as e:
                k.jobs.clear()
                note(run, e)
    finally:
        for n in ('door', 'now.conf', 'a.png', 'b.png', 'lock'):
            try:
                os.unlink(f'{run}/{n}')
            except OSError:
                pass


def note(run, e):
    import traceback
    with open(run + '/trouble', 'a') as f:
        f.write(time.strftime('%F %T ') + ''.join(traceback.format_exception(type(e), e, e.__traceback__)) + '\n')


if __name__ == '__main__':
    main()
