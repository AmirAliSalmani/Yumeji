# valley.py  who does what in the valley, and when: the director of the page (host.js) for the helper of the terminal. Same rules, same numbers.
# A moment t is counted in seconds; everything the two do begins on a full breath of 1.6 seconds, so that every drawing follows the last one
import math
from clouds import mood
from light import light

BREATH, BLOW, DIS, RUN, CLIMB = 1.6, 4.8, .42, 26, 1.8
PASS = dict(cranes=31, birds=46, flock=27, train=33, fire=62)      # how long what passes by can be seen
REST = dict(fire=51, cranes=20)
IN, OUT, HOMEWARD = 3.2, 3.4, 40      # so long before the end of their way along the shore they are in the house, when the door opens; so long somebody needs for the way home
NEVER = -1e9


def hash_(n):
    x = math.sin(n * 127.1) * 43758.5453
    return x - math.floor(x)


def soft(u):
    u = max(0, min(1, u))
    return u * u * (3 - 2 * u)


def F3(u):
    return 0 if u <= 0 else u - .5 if u >= 1 else u * u * u - .5 * u * u * u * u


def total(t, a, b):
    return (b - a) * F3((t - a) / (b - a))


WET = lambda n: '_rain' in n
SNOWY = lambda n: n.endswith('_snow') or n in ('back', 'snowman')
bare = lambda n: n[1:] if n[0] == '-' else n
dark = lambda h: light(h)['night'] > .9

STORY = {
    'join': dict(at='alone', do=['join'], snow=dict(at='alone_snow', do=['join_snow']), wet=dict(at='alone_rain', do=['join_wet'])),
    'part': dict(at='hands', do=['part'], fit=((0, 1, 2, 3), 8, 20), snow=dict(at='hands_snow', do=['part_snow'])),
    'home': dict(at='sit', do=['home', 'far_in'], fit=((0, 1, 2, 3), 19, 26), snow=dict(at='hands_snow', do=['out_snow', 'far_in_snow']), wet=dict(at='hands_rain', do=['out_wet', 'far_in_wet'])),
    'back': dict(at='away', do=['far_out', 'come'], snow=dict(at='away', do=['far_out_snow', 'come_snow']), wet=dict(at='away', do=['far_out_wet', 'come_wet'])),
    'lantern': dict(at='away', do=['far_out_lamp', 'come_tea', {'stay': 600}, 'leave_tea', 'far_in'], fit=((0, 1, 2, 3), 19.8, 26), snow=dict(at='away', do=['far_out_snow', 'come_tea_snow', {'stay': 600}, 'leave_tea_snow', 'far_in_snow'])),
    'hug': dict(at='hands', do=['hugging', {'stay': 13}, '-hugging'], fit=((0, 1, 2, 3), 5.4, 25), snow=dict(at='hands_snow', do=['hugging_snow', {'stay': 13}, '-hugging_snow']), wet=dict(at='hands_rain', do=['behind'])),
    'lean': dict(at='sit', do=['leaning', {'stay': 20}, '-leaning'], fit=((0, 1, 2), 16.5, 20, 5.2, 7.4), wet=dict(at='hands_rain', do=['glance_wet', {'stay': 5}, 'glance_wet'])),
    'nest': dict(at='hands', do=['nesting', {'stay': 20}, '-nesting'], fit=((0, 1, 2), 18, 29, 4.8, 6.8)),
    'nap': dict(at='face', do=['napping', {'stay': 9}, 'aside', {'stay': 12}, 'waking'], fit=((0, 1), 13, 17.5)),
    'read': dict(at='face', do=['reading', {'stay': 6}, 'chat', {'stay': 12}, 'chat', {'stay': 6}, '-reading'], fit=((0, 1, 2), 10, 17.5)),
    'picnic': dict(at='away', do=['feast', {'stay': 6}, 'steal', {'stay': 24}], fit=((0, 1, 2), 11.5, 14.5)),
    'cat': dict(at='face', do=['visit', {'stay': 34}], fit=((0, 1, 2), 9, 18)),
    'coat': dict(at='cool', do=['coating', {'stay': 34}], fit=((0, 2), 17.5, 21.5)),
    'braid': dict(at='face', do=['braiding'], fit=((0, 1, 2), 7, 11)),
    'stones': dict(at='hands', do=['stones'], fit=((1, 2), 9, 18.5)),
    'snowman': dict(at='hands_snow', do=['building', {'stay': 40}], fit=((3,), 9, 17)),
    # she alone, with the cat. He stays at home and leaves the light on
    'sketch': dict(at='away', do=['far_out_she', 'sketch_in', {'stay': 16}, 'sketch_look', {'stay': 45}, 'sketch_cat', {'stay': 12}, 'sketch_pet', {'stay': 20}, 'sketch_out', 'far_in_she'], fit=((0, 1, 2), 8, 17.2)),
    'clouds': dict(at='away', do=['far_out_she', 'clouds_in', {'stay': 14}, 'clouds_trace', {'stay': 24}, 'clouds_dandelion', {'stay': 28}, 'clouds_out', 'far_in_she'], fit=((0, 1), 10, 17)),
    'leaf': dict(at='away', do=['far_out_she', 'leaf_in', {'stay': 12}, 'leaf_light', {'stay': 22}, 'leaf_light', {'stay': 9}, 'leaf_go', 'far_in_she'], fit=((2,), 15, 17.4)),
}
HERS = {'sketch': 10, 'clouds': 14, 'leaf': 16.6}      # her own scenes, and the best hour for each
# small things that happen by themselves while a scene rests
IDLE = {'she_draw': ['sketch_look'], 'she_cat': ['sketch_pet'], 'she_sky': ['clouds_trace'], 'read': ['chat'], 'picnic': ['steal'], 'hands': ['glance'], 'hands_snow': ['glance_snow'], 'sit': ['glance_sit'], 'lap2': ['soothe'], 'catlap': ['purr'], 'hands_rain': ['glance_wet'] * 5 + ['behind'],
        'hands_rain_snow': ['glance_wet_snow'] * 5 + ['behind_snow'], 'gaze': ['notice', 'joy'], 'gaze_snow': ['notice_snow', 'joy_snow'], 'tea': ['sip', 'sip', 'flake'], 'tea_snow': ['sip_snow', 'sip_snow', 'flake_snow']}
SMALL = {x for v in IDLE.values() for x in v}
# he alone: a wish and the films for it, one for every way he may stand or sit
SOLO = {'lookup': dict(alone='lookup', alone_sit='lookup_sit', alone_snow='lookup_snow'), 'hold': dict(alone='hold', alone_sit='hold_sit', alone_snow='hold_snow'), 'tuck': dict(alone='tuck'), 'stretch': dict(alone='stretch'),
        'stroke': dict(alone_sit='stroke'), 'train': dict(alone='train', alone_sit='train_sit', alone_snow='train_snow'), 'brush': dict(alone_snow='brush'), 'coat': dict(alone='wearcoat'), 'sitdown': dict(alone='sitdown'),
        'standup': dict(alone_sit='standup'), 'nod': dict(alone_sit='nod'), 'wake': dict(alone_nap='wake'), 'twirl': dict(alone_rain='twirl', alone_rain_snow='twirl_snow'), 'palm': dict(alone_rain='palm', alone_rain_snow='palm_snow')}
WITH = {'stroke': 'pet', 'nod': 'lie', 'wake': 'rise', 'brush': 'shake'}      # what the cat does while he does this
UMBRELLA = {'far_in_she': 'far_in_she_wet', 'far_in': 'far_in_wet', 'far_out': 'far_out_wet', 'far_out_lamp': 'far_out_wet', 'come': 'come_wet', 'come_tea': 'come_wet', 'feast': 'come_wet'}      # what they do instead when it rains
BACK = ('leaning', 'facing', 'hugging', 'hugging_snow', 'nesting', 'reading')      # these films may also run backwards


class Film:
    __slots__ = 'to_', 'from_', 'n', 'kit'

    def __init__(self, a, b, n, kit):
        self.from_, self.to_, self.n, self.kit = a, b, n, kit


class Valley:
    def __init__(self, cast, films, season, hour, t, left=60):
        self.acts, self.outfits, self.day, self.films, self.cats = cast['acts'], len(cast['w']), cast['day'], films, films['cat']['a']
        self.season, self.hour, self.snow, self.phase, self.left = season, hour, 1, 14.8, left      # left: first column of the painting that can be seen
        self.cap = self.fur = self.wear = 0      # snow on them and on the cat, which outfit
        self.within, self.since = 0, NEVER      # who is in the house (0 nobody, 1 she, 2 both, 3 he), and since when
        self.today = self.damp = 0      # which day it is (every morning has its own mist), how much mist the last rain has left
        self.arc = self.arch = 0      # how much of a rainbow there is, and until when somebody wants to see one
        self.rain = self.dry = self.front = self.pour = 0      # rain: somebody wants it, dry: it takes a break, front: where the rain clouds are (0 behind the mountains, 1 above us, 2 gone), pour: how much falls
        self.auto, self.away, self.asleep, self.rest = 1, 300, 1200, 600      # seconds they stay in the house, the same when it is late (at dawn they come out in any case), seconds between two stories
        self.lampAt = NEVER      # not before this moment they sit under the lantern again
        self.pass_, self.asked, self.before_, self.passAt, self.fireAt = None, '', '', t + 70, NEVER
        self.gusts, self.before, self.now = [], 0, t
        self.name, self.act, self.a, self.rev, self.dx = '', 0, 0, 0, 0      # the loop or the film that runs
        self.todo, self.soon, self.fade = [], None, None      # what comes next, the film that begins with the next breath, one scene dissolves into another
        self.k = dict(here=1, sleep=0, since=0, act='', a=0, g=None, list=[])      # the cat
        self.gustAt, self.ideaAt, self.catAt, self.storyAt, self.turn, self.seenTrain, self.told, self.shelter = t + 6, t + 12, t + 8, t + 600, 0, -1, '', None
        self.was, self.fall = t, 0
        self.nocat = [math.inf, math.inf]      # from when to when the cat stays at home
        self.heard = lambda kind, name: None
        self.ways = {}

    # ---- wind and time
    def last(self):
        return self.gusts[-1] if self.gusts else None

    def over(self):
        return self.gusts[-1]['a'] + BLOW + 3.2 if self.gusts else 0

    @staticmethod
    def beat(t, start=0, by=BREATH):
        return start + math.ceil((t - start) / by - 1e-6) * by

    def slow(self):
        return not self.act and self.name in self.films and self.films[self.name]['n'] > 24      # a sleeper takes two breaths for one round

    def next(self, t):
        return self.beat(t, self.a, 2 * BREATH) if self.slow() else self.beat(t)

    def drift(self, t):
        s = 0
        for g in self.gusts:
            u = t - g['a']
            s = s + total(u, -.15, .95) - total(u, BLOW - .2, BLOW + 2.2)
        return self.before + .07 * t + .9 * s

    def gust(self, a):
        self.gusts.append({'a': a, 'seen': 0})
        if len(self.gusts) > 6:
            self.gusts.pop(0)
            self.before += .9 * (BLOW + .6)

    # ---- who is on stage
    def film(self, n, rev=0):
        f, t, k, c = self.acts[n]
        return Film(t, f, k, c) if rev else Film(f, t, k, c)

    def alone(self, n=None):
        return (self.name if n is None else n).startswith('alone')

    def hers(self, n):
        """a place or a film in which she is here without him"""
        return n.startswith('she_') or n in self.acts and 'she_' in ''.join(self.acts[n][:2])

    def lone(self, n):
        """the same, and her way along the shore"""
        return self.hers(n) or n.startswith(('far_out_she', 'far_in_she'))

    def hub(self):
        if self.act:
            return self.film(self.name, self.rev).to_
        return self.fade['to'] if self.fade and not self.fade.get('done') else self.name

    def rested(self):
        self.k.update(here=1, sleep=0, act='', g=None, list=[])

    def span(self, x):
        a = self.cats[x]
        return a['n'] / a['f']

    def askCat(self, x):
        self.catAt = max(self.catAt, self.now + 8)
        self.k['list'] = ['rise', x] if self.k['sleep'] and x != 'rise' else [x]

    def stage(self, n, t, fresh=False):
        was, old = self.film(self.name, self.rev) if self.act else None, self.name
        self.name, self.act, self.a, self.rev = n, 0, t, 0
        if n == 'away':
            self.k['here'] = 0
            self.storyAt = t + (self.asleep if self.late() else 90 if old.startswith('far_in_she') else self.away)      # when she comes home, he has sat inside long enough
            x = self.todo[0] if self.todo else ''
            if was and (old.startswith('far_in') or (was.from_ != 'away' and not self.near_(self.todo) and not (isinstance(x, str) and x.startswith('far_in')))):      # at home they change their clothes, behind the tree they do not
                self.wear += 1
        else:
            F = self.films[n]
            if fresh or not self.k['here'] or (was and was.kit) or 'cat' not in F:
                self.rested()
            self.dx = F.get('cat') or 0
            if F.get('kit'):
                self.k['here'] = 0
            if n.startswith('she_'):      # first she has some peace
                self.ideaAt, self.gustAt = max(self.ideaAt, t + 14), max(self.gustAt, t + 7)
        self.heard('loop', n)

    def tell(self, L):
        self.todo = [dict(x) if isinstance(x, dict) else x for x in L]
        self.soon = None
        self.gustAt, self.ideaAt, self.catAt = max(self.gustAt, self.now + 9), max(self.ideaAt, self.now + 12), max(self.catAt, self.now + 5)

    def cut(self, n, L=()):
        self.fade = self.soon = None
        self.stage(n, self.now, True)
        if n == 'alone_nap':
            self.k.update(sleep=1, since=self.now)
        for g in self.gusts:
            if g['a'] + BLOW > self.now:
                g['a'] = min(g['a'], self.now - BLOW - 2.4)
        self.cap = self.cap if self.season == 3 else 0
        self.tell(L)
        if L or n != 'away':
            self.storyAt = self.now + self.rest

    def cold(self):
        return '_snow' if self.season == 3 else ''

    def raining(self):
        return bool(self.rain) and not self.dry

    def late(self):
        return self.hour >= 22 or self.hour < 5

    def tea(self, n=None):
        return (self.hub() if n is None else n).startswith('tea')

    def packing(self, n):
        """from the blanket under the lantern home"""
        return ['leave_' + n, 'far_in' + ('_wet' if self.raining() else '') + self.cold()]

    @staticmethod
    def near_(todo):
        """are they only behind the tree, and come back in a moment?"""
        return bool(todo) and isinstance(todo[0], dict) and bool(todo[0].get('near'))

    def comeback(self):
        """from the house to the shore, or, when they have only just left the picture, from behind the tree"""
        return [{'stay': 2, 'near': 1}] if self.act and not self.name.startswith('far_') else ['far_out' + self.cold()]

    @property
    def wet(self):
        """how much of the sky the rain clouds cover"""
        return min(self.front, 2 - self.front)

    @wet.setter
    def wet(self, x):
        self.front = x

    def way(self, a, b):
        """from one resting scene to another by films that lead there. If there is no way: the scene dissolves"""
        if a == b:
            return []
        if (a, b) in self.ways:
            return list(self.ways[a, b])
        D, P, more = {a: 0}, {}, True
        while more:
            more = False
            for n in self.acts:
                for rev in ((0, 1) if n in BACK else (0,)):
                    f = self.film(n, rev)
                    if f.from_ == f.to_ or f.from_ not in D or ((WET(f.from_) or WET(f.to_)) and not WET(a) and not WET(b)):
                        continue
                    d = D[f.from_] + f.n + (600 if f.to_ == 'away' else 0)
                    if d < D.get(f.to_, 1100):
                        D[f.to_], P[f.to_], more = d, (f.from_, ('-' if rev else '') + n), True
        if b not in P:
            return [{'to': b}]
        L, x = [], b
        while x != a:
            L.insert(0, P[x][1])
            x = P[x][0]
        self.ways[a, b] = list(L)
        return L

    def storyOf(self, n, v=None):
        s, c = STORY[n], '_snow' if (self.season if v is None else v) == 3 else ''
        if self.raining() and 'wet' in s:
            w = s['wet']
            return dict(at='away' if w['at'] == 'away' else w['at'] + c, do=[x + c if isinstance(x, str) else x for x in w['do']])
        return s['snow'] if c and 'snow' in s else s

    def fits(self, n):
        f, h = STORY[n].get('fit'), self.hour
        if n in HERS and (self.rain or self.front or n == 'clouds' and mood(self.today) == 'clear'):      # she goes out when it is dry, and she needs clouds to look at
            return False
        return bool(f) and self.season in f[0] and any(a <= h < b or h + 24 < b for a, b in zip(f[1::2], f[2::2]))

    # what cannot be done under an umbrella waits until the rain takes a break
    def when(self, x):
        return self.pour < .06 if x == 'dry' else self.pour > .02 or not self.raining()

    def story(self, n, soon=False):
        """soon: somebody waits for it. Then they do not go home first to fetch what they need, it lies behind the tree"""
        s, pause = self.storyOf(n), self.raining() and 'wet' not in STORY[n]
        self.heard('story', n)
        self.storyAt = self.now + self.rest
        if pause:
            self.dry = 1
        if n == 'lantern':
            self.lampAt = self.now + 8000      # once in a night
        first = [{'when': 'dry'}] if pause else [{'when': 'drops'}] if self.raining() and self.hub() != 'away' and not WET(self.hub()) else []
        h, do, c = self.hub(), s['do'], self.cold()
        go = [*(self.way(h, 'alone' + c) + ['off' + c] if soon and s['at'] == 'away' and self.alone(h) else self.way(h, s['at'])), {'stay': 1}]      # he alone goes home on his own
        if n == 'lantern' and self.tea(h):      # they are sitting there already, and stay longer
            go, do = [], ['sip' + c, *do[2:]]
        elif s['at'] == 'away' and h != 'away':
            far = do[0].startswith('far_out')
            if far and not soon:      # first they really go home, and the lights go on
                go[-1:] = ['far_in' + ('_wet' if WET(h) else '') + c, {'stay': 26}]
            else:
                go[-1], do = {'stay': 3, 'near': 1}, do[1:] if far else do
        self.tell([*first, *go, *do])

    def call(self, n):
        """somebody wants to see one of her own scenes: she comes as soon as she can. If she is out there for it already, she stays longer"""
        h, do, wet = self.hub(), STORY[n]['do'], self.raining()
        here = next((i + 1 for i, x in enumerate(do) if isinstance(x, str) and self.film(x).to_ == h), 0) if self.hers(h) else 0
        if not (here or self.hers(h) or self.act or self.todo or self.soon or self.fade):
            return self.story(n, True)
        self.dry = int(bool(self.rain))
        if here and not self.fade:      # when she is at rest, something happens at once
            self.tell(do[here + (not self.act):])
        else:
            self.leap('away', [{'when': 'dry'}] * wet + do[1:])

    def ask(self, x):
        h, w, best = self.hub(), SOLO[x], None
        pause = WET(h) and not any(WET(p) for p in w)
        for p in w:
            L = self.way(h, p)
            if any(isinstance(q, dict) or not self.alone(self.film(bare(q), q[0] == '-').to_) for q in L):
                continue
            if best is None or len(L) < len(best):
                best = [*L, w[p]]
        if not best:
            return False
        if x == 'train':
            T, p, now = self.trainAt(self.now), self.pass_, self.now
            if p and p['n'] != 'train' and now < p['a'] + (REST.get(p['n']) or PASS[p['n']]):
                self.asked = 'train'
                return True
            self.passAt = max(self.passAt, now + 150)
            if not T or T > 8.6:
                self.pass_ = dict(n='train', a=now - max(0, self.left / RUN - .6))
            w = self.pass_['a'] + 7.6 - now
            if w > 0 and not (T and T <= 8.6):
                best.insert(len(best) - 1, {'stay': w})
        if pause:
            self.dry = 1
            best.insert(0, {'when': 'dry'})
        self.tell(best)
        return True

    def pick(self, L):
        s = 0
        for x in L:
            s += x[1]
        self.turn += 1
        r = hash_(self.turn * 1.7 + 3) * s
        for x in L:
            r -= x[1]
            if r <= 0:
                return x[0]
        return L[0][0]

    # ---- the director: ends what is over, begins what is next, and now and then has an idea of its own
    def direct(self, t):
        self.now, k = t, self.k
        self.passing(t)
        todo = self.todo
        if todo and isinstance(todo[0], dict) and todo[0].get('till') and self.name.startswith('gaze') and not (self.pass_ and self.pass_['n'] == 'fire'):
            todo[0]['till'] = min(todo[0]['till'], t)      # nobody looks up when there is nothing to see
        if self.act and t >= self.a + self.film(self.name).n / 15 - 1e-3:
            f = self.film(self.name, self.rev)
            self.stage(f.to_, self.a + f.n / 15)
        if self.fade and not self.fade.get('done') and t >= self.fade['a'] + DIS:
            self.wear += self.fade.get('wear', 0)
            self.stage(self.fade['to'], t, True)
            self.fade['done'] = t
        if self.fade and self.fade.get('done') and t >= self.fade['done'] + DIS:
            self.fade = None
        if k['act'] and t >= k['a'] + self.span(k['act']) - 1e-3:
            x = k['act']
            k['act'] = ''
            if x == 'lie':
                k['sleep'], k['since'] = 1, k['a'] + self.span(x)
            if x == 'rise':
                k['sleep'] = 0
            if x not in ('ear', 'sweep'):
                self.fur = 0
        g = self.last()
        if g and t >= g['a'] and not g['seen']:
            g['seen'] = 1
            k['g'] = g if k['here'] and not k['sleep'] and not k['act'] else None
        if not self.act and not self.fade and self.todo:
            x = self.todo[0]
            if isinstance(x, dict):
                if 'stay' in x:
                    if x.get('till') is None:
                        x['till'] = t + x['stay']
                    if t >= x['till'] - 1e-3:
                        self.todo.pop(0)
                elif 'when' in x:
                    if self.when(x['when']):
                        self.todo.pop(0)
                else:
                    self.todo.pop(0)
                    self.fade = dict(a=t, to=x['to'])
            elif x == 'far_out_she' and self.raining():      # she stays at home then
                self.tell([])
                self.storyAt = t + 20
            else:
                if self.raining():      # it has begun to rain since they made their plan
                    if x.startswith(('come_tea', 'feast')):      # nobody spreads a blanket now
                        self.todo, self.lampAt = [x], min(self.lampAt, t + 900)
                    elif self.name == 'away' and self.film(bare(x)).to_.startswith('she_'):      # she turns back
                        x, self.todo = 'far_in_she', ['far_in_she']
                    x = self.todo[0] = UMBRELLA.get(x.replace('_snow', ''), x) + (self.cold() if x.replace('_snow', '') in UMBRELLA else '')
                n, rev = bare(x), 1 if x[0] == '-' else 0
                f, mate = self.film(n, rev), WITH.get(n)
                calm = not k['here'] or (not f.kit and not mate) or (not k['act'] and not (k['sleep'] and (f.kit or mate == 'pet')))
                if not calm:
                    k['list'] = [] if k['act'] else ['rise']
                elif not self.soon:
                    self.soon = dict(n=n, rev=rev, a=self.next(t + .03))
        s = self.soon
        if s and t >= s['a']:
            self.todo.pop(0)
            self.name, self.act, self.rev, self.a = s['n'], 1, s['rev'], s['a']
            if self.film(s['n']).kit:
                k['here'], k['act'] = 0, ''
            if s['n'].startswith(('gust', 'hold', 'leaf_go')):
                self.gust(s['a'])
            if s['n'] in SMALL:
                self.ideaAt = max(self.ideaAt, s['a'] + 40 + 30 * hash_(s['a']))
            x = WITH.get(s['n'])
            if x and k['here'] and not self.film(s['n']).kit and (x == 'rise') == bool(k['sleep']):
                k.update(act=x, a=s['a'], g=None, list=[])
                self.catAt = max(self.catAt, s['a'] + self.span(x) + 5)
            self.soon = None
            self.heard('film', self.name)
        if k['here'] and not k['act'] and k['list']:
            x, a = k['list'][0], self.next(max(t + .05, self.over() if k['g'] else 0))
            if a - t < BREATH + .1:
                k['list'].pop(0)
                if (x == 'rise') == bool(k['sleep']):
                    k.update(act=x, a=a, g=None)
        first = self.todo[0] if self.todo else None
        rest = not self.act and not self.fade and not self.soon and (first is None or (isinstance(first, dict) and bool(first.get('till')) and first['till'] - t > 10))
        free, n, tr = rest and not self.todo, self.name, self.trainAt(t)
        if self.dry and free and not self.pass_ and not self.asked:
            self.dry = 0
        if not self.act and not self.fade and not self.soon and self.weather(n, free):
            return
        if not self.auto:
            return
        if free and self.alone(n) and not WET(n):      # the first snow: he wants his coat. When the train comes, he often looks after it
            if self.season == 3 and n == 'alone' and self.ask('coat'):
                return
            if 5.8 < tr < 7.4 and self.seenTrain != self.pass_['a']:
                self.seenTrain = self.pass_['a']
                if hash_(self.seenTrain * 3.7) < .6 and self.ask('train'):
                    return
        if rest and t > self.gustAt:
            self.gustAt = t + 26 + 18 * hash_(t * 1.9)
            if n == 'away':
                self.gust(t + .6)
            elif not tr:
                h = SOLO['hold'].get(n)
                x = h if h and hash_(t) < .4 else 'gust_' + n
                if x in self.acts:
                    self.todo.insert(0, x)
            return
        if rest and t > self.ideaAt:
            self.ideaAt = t + 15 + 10 * hash_(t * .7)
            late = light(self.hour)['night'] > .6
            if not self.alone(n):
                L = IDLE.get(n)
                if L:
                    self.ideaAt = t + (11 + 6 * hash_(t * .9) if n.startswith('gaze') else 34 + 40 * hash_(t * .9))
                    self.todo.insert(0, L[math.floor(hash_(t * 3.1) * len(L))])
                    return
            elif free and not tr:
                if WET(n):
                    x = self.pick([('twirl', 2), ('palm', 3)])
                elif n == 'alone_nap':
                    x = 'wake'
                elif n == 'alone_snow':
                    x = 'brush' if self.cap > 1.6 else 'lookup'
                else:
                    x = self.pick([('lookup', 3), ('stroke', 4), ('standup', 2), ('nod', 1.6 if late else .3)] if n == 'alone_sit' else [('tuck', 3), ('lookup', 3), ('stretch', 1.4), ('sitdown', 2.4)])
                if self.ask(x):
                    return
        if free and n == 'away' and not self.late() and self.storyAt > t + self.away + 1:      # it is dawn
            self.storyAt = t + 25
        if free and t > self.storyAt:
            self.storyAt = t + self.rest
            if n == 'away':
                L = [x for x in HERS if self.told not in HERS and self.fits(x) and not self.nocat[0] < t < self.nocat[1]]
                if L and hash_(t * .59) < .5:      # sometimes she goes out alone, but not twice in a row
                    self.told = L[math.floor(hash_(t * .37) * len(L))]
                    self.story(self.told)
                    return
                self.story('lantern' if self.fits('lantern') and t > self.lampAt and not self.raining() else 'back')
                return
            if n.startswith('she_'):      # nothing else is planned: she goes home
                self.tell([*self.way(n, 'away'), 'far_in_she'])
                return
            if self.tea(n):
                self.tell(self.packing(n))
                return
            if self.alone(n):
                if WET(n) or all(isinstance(x, str) for x in self.way(n, 'hands' + self.cold())):
                    self.story('join')
                self.storyAt = t + self.rest * .4
                return
            L = [x for x in ('hug', 'home', 'lean') if x != self.told] if WET(n) else [x for x in STORY if self.fits(x) and x != self.told and (x != 'lantern' or t > self.lampAt)]
            L += [x for x in L if x in HERS] + ['leaf'] * ('leaf' in L)      # her own scenes come more often than one of theirs, the one with the leaf has only two hours in a day
            if self.nocat[0] < t < self.nocat[1]:      # without the cat: only scenes in which it is not drawn
                L = [x for x in L if not any(isinstance(q, str) and self.film(bare(q)).kit for q in self.storyOf(x)['do'])]
            if L:
                self.told = L[math.floor(hash_(t * .37) * len(L))]
                self.story(self.told)
            return
        if t > self.catAt:
            self.catAt = t + 7 + 7 * hash_(t * 2.3)
            if k['here'] and not k['act'] and not k['sleep'] and not self.soon and not (self.todo and isinstance(self.todo[0], str) and self.film(bare(self.todo[0])).kit):
                k['list'] = [self.pick([('lookup', 5), ('ear', 3)] if self.pass_ and self.pass_['n'] != 'train' else [('ear', 3), ('sweep', 3), ('lookup', 2), ('play', 0 if WET(n) or self.rain or self.dx < -40 else 1.6)])]

    # ---- the weather: first the wind, then a dark front climbs up behind the mountains and comes over us, then it pours. When the rain stops, the front moves on. With the first drops the umbrella opens
    def brew(self, dt):
        f = self.front
        if self.raining():
            if not f:
                self.gustAt = min(self.gustAt, self.now + .3)
            f = min(1, f + dt / (26 if f < .24 else 48)) if f <= 1 else max(1, f - dt / 16) if f < 1.12 else f + dt / 18      # quickly over the ridge, then slowly up the sky; the last front has to go before the next one comes
        elif 0 < f < .3:
            f = max(0, f - dt / 32)      # it had only just looked over the mountain
        elif 0 < f < 1:
            f = min(1, f + dt / 24)      # it passes without rain
        elif f and self.pour < .5:
            f += dt / (20 if self.dry else 38)
        self.front = f if f < 2 else 0
        self.pour = max(0, min(1, self.pour + (dt / 15 if self.raining() and .62 < f < 1.12 and not self.hers(self.name) else -dt / (5 if self.dry else 10))))

    def bow(self, dt):
        """the rainbow, 0 to 1: it appears while the front leaves and stays for a good minute, as long as the sun is not before us and not too high"""
        leaves = self.front > 1.3 and self.pour < .4 or self.now < self.arch
        self.arc = min(1, self.arc + dt / 9) if leaves else max(0, self.arc - dt / (6 if self.raining() else 80))
        return soft(self.arc * 1.7) * self.sunny()

    def sunny(self):
        """how well a rainbow can be seen at this hour"""
        h = self.hour
        return soft((h - 5.7) / 1.1) * (1 - soft((h - 14.6) / 1.6)) * (1 - .3 * soft((h - 9.5) / 2.5))

    def mist(self, dt):
        """how much mist there is, 0 to 1: some in the morning, more on one day and less on another, a little on autumn evenings, and for a few minutes after the rain"""
        h, d = self.hour, hash_(self.today % 997 * 1.7 + 3)
        m = (.85, .62, 1, .7)[self.season] * (.2 if d < .2 else .4 + .6 * d) * soft((h - 4.9) / 1.2) * (1 - soft((h - 7.7) / 1.9))
        if self.season == 2:
            m = max(m, .40 * soft((h - 17.9) / 1.2) * (1 - soft((h - 20.1) / 1.2)))
        self.damp = min(1, self.damp + dt / 14) if self.front > 1 and self.pour < .3 else max(0, self.damp - dt / 240)
        return max(m * (1 - self.wet), .66 * soft(self.damp * 1.25) * (1 - .4 * light(h)['night']))

    def safe(self):
        """does what they are about to do lead under the umbrella or home?"""
        for x in self.todo:
            if isinstance(x, str):
                f = self.film(bare(x), x[0] == '-').to_
                if WET(f) or f == 'away':
                    return True
            elif 'when' in x or ('to' in x and WET(x['to'])):
                return True
            elif 'stay' in x and (x['till'] - self.now if x.get('till') else x['stay']) > 2:
                return False
        return False

    def weather(self, n, free):
        if n == 'away':
            return False
        if n.startswith('she_'):      # the drops wait until she has packed her things
            if self.raining() and not self.safe():
                self.tell([*self.way(n, 'away'), 'far_in_she'])
            return self.raining()
        a, c = 'alone' if self.alone(n) else 'hands', self.cold()
        if self.raining() and not WET(n):
            if (self.shelter is self.todo and self.todo) or self.safe():
                return True
            if n != a + c:
                self.tell(self.packing(n) if self.tea(n) else self.way(n, a + c))
            elif self.pour > .02:
                self.tell(['open_' + a + c])
            elif self.todo:
                self.tell([])
            elif self.front < .2 and self.now > self.gustAt and 'gust_' + n in self.acts:      # the wind comes before the rain
                self.gustAt = self.now + 26
                self.todo.insert(0, 'gust_' + n)
                return True
            self.shelter = self.todo
            return True
        if not self.raining() and WET(n) and free:
            if self.pour < .1:
                self.tell(['close_' + a + ('_snow' if n.endswith('_snow') else '')])
            return True
        return False

    # ---- who passes by itself: one thing at a time, and minutes of quiet in between. bring(n): somebody asks for it
    def bring(self, n):
        self.asked = n

    def may(self):
        h, s, L = self.hour, self.season, [('train', 3)]
        if not self.rain and self.wet < .1:
            if 5.6 <= h < 18.6 or dark(h):
                L.append(('cranes', .6 if dark(h) else 3 if s in (0, 2) else 1.6))
            if 5.4 <= h < 17.4:
                L.append(('birds', 3))
            if 17 <= h < 19.6:
                L.append(('flock', 5))
            if 20.5 <= h < 23.6 and self.now > self.fireAt:
                L.append(('fire', 1.2))
        M = [x for x in L if x[0] != self.before_ or (x[0] == 'train' and dark(h))]
        return M or L

    def passing(self, t):
        p = self.pass_
        if p and (t > p['a'] + PASS[p['n']] or (p['n'] == 'birds' and (p.get('gone') or 0) > 0 and t > p['a'] + p['gone'] + 3.4) or (p['n'] == 'fire' and (self.wet > .6 or light(self.hour)['night'] < .5))):
            self.pass_ = None
        if self.pass_ and t < p['a'] + (REST.get(p['n']) or PASS[p['n']]):
            if self.asked and t < p['a'] + .2:
                self.pass_ = None
            else:
                if self.asked and p['n'] == 'birds':
                    gone = p.get('gone')
                    p['gone'] = min(1e9 if gone is None else gone, max(5.2, t - p['a']))
                return
        own = not self.asked
        if own and not (self.auto and t > self.passAt):
            return
        x = self.asked or self.pick(self.may())
        if x != 'train' and self.wet > .25:      # the clouds have to go first
            if not own:
                self.dry = 1
            return
        self.asked, self.before_ = '', x
        a = self.next(t + .05)
        self.pass_ = dict(n=x, a=a - (.5 if x == 'cranes' else 0))
        self.passAt = a + PASS[x] + (280 + 240 * hash_(a)) * (1.35 if dark(self.hour) or self.rain else 1)
        if x == 'fire':
            self.fireAt = a + 9 * 3600      # they are something special: once in nine hours at most, however short the days are
        self.heard('pass', x)
        h, c, free = self.hub(), self.cold(), not self.act and not self.fade and not self.soon and not self.todo
        if x == 'fire' and self.tea(h):      # from the blanket they can see it well
            self.todo[:0] = [{'stay': 4}, 'flake' + c, {'stay': 5}, 'flake' + c]
        elif x == 'fire' and (not own or free):      # whoever is outside or at home comes and looks
            self.tell([*(self.comeback() if h == 'away' else []), *self.way(h, 'gaze' + c), {'stay': 0, 'till': self.pass_['a'] + 50}, 'gazed' + c])
        if x == 'cranes' and free:
            if h == 'hands' + c:
                self.tell(['cranes_two' + c])
            elif h == 'alone' + c:
                self.tell(['cranes_one' + c])
            elif h == 'alone_sit':
                self.tell(['lookup_sit'])
        if x != 'train':
            self.catAt = min(self.catAt, t + (4.5 if x == 'birds' else 3))

    def trainAt(self, t):
        p = self.pass_
        return t - p['a'] if p and p['n'] == 'train' and p['a'] <= t < p['a'] + PASS['train'] else 0      # seconds since the engine came in at the left edge

    # ---- which drawing is on stage, and the cat, when it is not part of the film
    def shown(self, t):
        F = self.films.get(self.name)
        if F is None:
            return None
        if self.act and t >= self.a:
            k = min(F['n'] - 1, max(0, math.floor((t - self.a) * 15 + 1e-3)))
            return F, self.drawing(F, F['n'] - 1 - k if self.rev else k)
        return F, math.floor((max(0, t - self.a) if self.slow() else t) * 7.5 + 1e-3) % len(F['k'])

    @staticmethod
    def drawing(F, tick):
        of = F.get('of')
        if of is None:
            of, i, K = [], 0, F['k']
            for x in range(F['n'] + 1):
                while i + 1 < len(K) and K[i + 1] <= x:
                    i += 1
                of.append(i)
            F['of'] = of
        return of[tick]

    @staticmethod
    def page(a, k):
        r, i = a['r'], 0
        while k >= r[i + 1]:
            k -= r[i + 1]
            i += 2
        return r[i] + k

    def catShown(self, t):
        k, A, f = self.k, self.cats, math.floor
        if not k['here'] or self.nocat[0] <= t < self.nocat[1]:
            return None
        if k['act'] and t >= k['a']:
            a = A[k['act']]
            i = min(a['n'] - 1, f((t - k['a']) * a['f'] + 1e-3))
        elif k['sleep']:
            a = A['doze']
            i = f(max(0, t - k['since']) * a['f'] + 1e-3) % a['n']
        elif k['g'] and k['g']['a'] <= t < k['g']['a'] + BLOW + 3.2:
            a, u = A['gust'], t - k['g']['a'] + 1e-3
            i = f(u * 15) if u < BREATH else 24 + f((u - BREATH) * 15) % 24 if u < BLOW else 48 + min(47, f((u - BLOW) * 15))
        else:
            a = A['quiet']
            i = f(t * a['f'] + 1e-3) % a['n']
        return self.page(a, i), a, i

    def leap(self, place, L=()):
        """they dissolve and are somewhere else a moment later: when a scene is called that begins at another place"""
        self.soon = None
        self.tell(L)
        self.fade = dict(a=self.now, to=place, wear=1)      # other clothes, but not before nobody can be seen
        self.storyAt = self.now + self.rest

    def settle(self, waited):
        """the terminal has rested for so many seconds: everybody is where their last film led them, and what was in the air has gone on"""
        for g in self.gusts:
            g['a'] -= waited
        p = self.pass_
        if p:
            p['a'] -= waited
            if p['n'] != 'train' or self.now > p['a'] + PASS['train']:
                self.pass_ = None
        if self.act and self.now < self.a + self.film(self.name).n / 15 - .01 or self.fade:
            place = self.hub()
            self.fade = self.soon = None
            self.stage(place, self.now, True)
        self.k.update(act='', g=None, list=[])

    def startled(self):
        """the small birds fly off when a gust comes"""
        p = self.pass_
        if p and p['n'] == 'birds' and p.get('gone') is None:
            g = next((g for g in self.gusts if p['a'] + 14 < g['a'] < p['a'] + PASS['birds'] - 5), None)
            if g:
                p['gone'] = g['a'] - p['a'] + .35

    # ---- the light in the house
    def indoors(self, t):
        """who is in the house: 0 nobody, 1 she, 2 both, 3 he"""
        n, u = self.name, t - self.a
        if n == 'away':      # between the walk along the shore and the moment they come into the picture nobody is there
            x = self.todo[0] if self.todo else self.soon and self.soon['n']
            if isinstance(x, str) and self.lone(x):
                return 2 if x.startswith('far_out') else 3
            return 0 if (isinstance(x, str) and not x.startswith('far_out')) or self.near_(self.todo) else 2
        if n.startswith('far_'):
            return 2 if (u > self.film(n).n / 15 - IN if n.startswith('far_in') else u < OUT) else 3 if self.lone(n) else 0
        if self.hers(n):
            return 3
        return 1 if self.alone(self.film(n, self.rev).from_ if self.act else n) and not n.startswith('join') else 0

    def settled(self):
        """somebody opens the terminal: whoever is at home has been there for a long time"""
        self.within, self.since = self.indoors(self.now), NEVER

    def lamps(self, t):
        """how bright it is in her room under the roof, in the big room, and in the small window beside the door, 0 to 3 each. Who leaves puts out the light before the door opens, and the small one shines for whoever is out.
        Late in the evening the big room gets dark first, then the one under the roof; a little light always stays"""
        who, h, n = self.indoors(t), (self.hour + 12) % 24, self.name      # h: 0 is noon, 12 midnight
        if who != self.within:
            self.since = t + (HOMEWARD if who in (1, 3) and self.within == 0 else 0)
            self.within = who
        v = t - self.since
        roof = 3 if who in (1, 2) and v > (28 if who == 2 else 0) and (not 11.6 < h < 17.25 or v < 150) else 0
        room = 3 if (who == 2 or who == 3 and v >= 0) and (not 11.2 < h < 17.05 or v < 40) else 0
        small = 1 if who == 2 and 11.3 < h < 16.95 and v > 34 else 3
        if n.startswith('far_out') and who:
            roof, room, small = 0 if t > self.a + .1 else roof, 3 if t < self.a + 3.1 or self.lone(n) else 0, 3
        return roof | room << 2 | small << 4

    # ---- one tick of the timetable
    def step(self, t):
        dt = min(.1, max(0, t - self.was))
        self.was = t
        self.direct(t)
        g, k, name = self.last(), self.k, self.name
        w = 1 if g and g['a'] < t < g['a'] + BLOW else 0
        winter = self.season == 3
        self.fall = min(1, self.fall + dt * .3) if winter and self.wet < .3 else max(0, self.fall - dt * .2)
        self.brew(dt)
        if winter:
            if self.act and name == 'brush':
                u = t - self.a
                self.cap = self.cap if u < 1 else max(min(self.cap, 1.2), self.cap - dt * .9) if u < 2.7 else max(0, self.cap - dt * 1.6)
            elif self.act and not name.startswith(('gust', 'hold', 'glance', 'look', 'train')):
                self.cap = max(0, self.cap - dt * 1.1)
            elif name == 'away':
                self.cap = 0
            else:
                self.cap = max(.3 if self.cap > .3 and not self.pour else 0, min(2.6, self.cap + dt * (self.snow * self.fall * .05 - w * .4 - self.pour * .3)))
            if self.soon and self.film(self.soon['n']).kit:
                self.fur = max(0, self.fur - dt * 1.6)
            elif not k['act'] or k['act'] == 'ear':
                self.fur = max(0, min(1.9, self.fur + dt * (self.snow * self.fall * .035 - w * .2 - self.pour * .3)))
        X, c, f = self.shown(t), self.catShown(t), self.fade
        fd = (min(1, (t - f['done']) / DIS) if f.get('done') else 1 - min(1, (t - f['a']) / DIS)) if f else 1
        row = 0
        if X:
            row = 1 + self.day + self.wear % (self.outfits - self.day) if X[0].get('coat') or SNOWY(name) or winter else 1 + self.wear % self.day
        cat, fur = None, 0
        if c:
            n, ca, i = c
            at = ca.get('at')
            if winter:
                u, moves = t - k['a'], k['act'] and k['act'] not in ('ear', 'sweep')
                fur = self.fur * (1 - soft((u - .5) / .8 if k['act'] == 'shake' else u / .5)) if moves else self.fur
            cat = (n, self.dx + (at[i * 2] if at else 0), at[i * 2 + 1] if at else 0, i if ca.get('toy') and i < ca['n'] - 1 else -1, self.dx)
        return dict(f=name, i=X[1] if X else -1, row=row, fd=fd, cat=cat, fur=fur, cap=self.cap if winter else 0, lamps=self.lamps(t), wet=self.wet, front=self.front, pour=self.pour, mist=self.mist(dt), bow=self.bow(dt), fall=self.snow * self.fall if winter else 0, g=g['a'] if g else -99, X=self.drift(t), p=self.pass_)
