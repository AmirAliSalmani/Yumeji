# words.py  the commands of the terminal, and what the valley answers
import json
import math
import os
import re
import time
from clouds import mood
from light import light
from valley import HERS, PASS, REST, STORY, WET, bare, dark

CONF = os.environ.get('XDG_CONFIG_HOME') or os.path.expanduser('~/.config')
TOP = CONF + '/ghostty'
TIGHT = 'Your desktop shows its letters in another size now. Close all Ghostty windows once, and the valley is back.\n'
HEART, FLOWER, KEY, SOFT, PLAIN = '\x1b[35m♡\x1b[0m ', '\x1b[35m✿\x1b[0m ', '\x1b[33m', '\x1b[90m', '\x1b[0m'
PLAY = {      # a scene: its season if it cannot happen now
    'home': 2, 'back': 0, 'lantern': 3, 'hug': 1, 'lean': 2, 'nest': 0, 'nap': 1, 'read': 1, 'picnic': 0, 'cat': 2, 'coat': 2, 'braid': 0, 'stones': 1, 'snowman': 3, 'join': 1, 'part': 1, 'sketch': 0, 'clouds': 1, 'leaf': 2}
SEASON = ('spring', 'summer', 'autumn', 'winter')
SETTINGS = ('rain', 'snow', 'sakura', 'fireflies', 'neko', 'sparkle', 'focus', 'calm', 'night', 'day', 'clock')      # words that stay switched on
MARK = r'\n?# >>> yumeji\n(?s:.*?)# <<< yumeji\n'      # the block in your files
SAY = {
    'home': 'It is late. He packs his things, and they walk home past the tree.', 'back': 'The door of the mill opens, and two tiny figures come out.', 'lantern': 'He hangs the lantern on the low branch. She spreads the blanket, and they drink tea in its light.',
    'hug': 'They turn to each other, and she disappears in his arms.', 'lean': 'She lets her head sink on his shoulder, and his arm comes around her.', 'nest': 'He sits down, and she leans back into his arms.', 'nap': 'He reads to her. Her eyes fall shut, and she sinks into his lap.',
    'read': 'Back to back, each with a book.', 'picnic': 'They bring a basket. She spreads the cloth, he unpacks, she pours the tea.', 'cat': 'The cat comes over, climbs on her lap, turns around once and falls asleep.', 'coat': 'She is cold. He takes off his coat and puts it around her shoulders.',
    'braid': 'He braids her hair. The first try falls apart, the second one holds.', 'stones': 'Who makes a stone jump more often? He gets three jumps, she gets five.', 'snowman': 'They build a snowman, and it gets his scarf.', 'join': 'She comes along the path, waves, and takes his hand.', 'part': 'A kiss on the cheek, and she goes ahead. He looks after her.',
    'sketch': 'She sits down by the lake and draws, until the cat lies down on the paper.', 'clouds': 'She lies down in the grass and watches the clouds.', 'leaf': 'A leaf dances down beside her. She catches it and holds it against the sun.'}
SAY['day'] = f'For this it has to be dark. Type {KEY}yumeji night{PLAIN} first, and then call it again.'
WETSAY = {'home': 'Arm in arm under one umbrella they walk home, and the cat runs ahead.', 'back': 'The door of the mill opens, and two tiny figures come out under an umbrella.', 'hug': 'He tips the umbrella, so that nobody sees the kiss. Only the cat.', 'join': 'She has no umbrella. She comes running and slips under his.', 'lean': 'He is not looking at the rain at all.'}
COMES = {      # what passes by: when it can come, another hour if it cannot come now, what is said about it
    'train': (lambda h: True, 0, lambda v: 'The little train drives along the far shore, and its steam hangs in the air.'), 'cranes': (lambda h: 5.5 < h < 18.8 or dark(h), 16.8, lambda v: 'A family of cranes flies past the big mountain.'),
    'birds': (lambda h: 5.3 < h < 17.8, 9.6, lambda v: ('Three white-eyes land in the blossoms.', 'Three swallows rest in the tree for a moment.', 'Three redstarts sit in the golden tree for a while.', 'Three long-tailed tits, round as snowballs, sit on the bare branches.')[v]),
    'flock': (lambda h: 16.5 < h < 19.9, 18.1, lambda v: 'A big flock turns over the forest and looks for a place to sleep.'), 'fire': (dark, 21.6, lambda v: 'Fireworks over the far shore, and the lake shows it all again.')}
THEMES = {
    'night': dict(background='#221a2c', foreground='#f8e6df', cursor='#ff9a7a', select='#5b3f5c', palette='#4a3a55 #ff7f73 #a5d6a0 #f2c766 #a3b8ff #e6a5e6 #92d8d4 #e9d8d8 #ae9bbb #ff9d8a #bfe8b8 #ffdc8c #bfceff #f3c0f3 #b2e9e5 #fff6f0'),
    'day': dict(background='#fffaf5', foreground='#4a2c24', cursor='#b8442c', select='#ffd9c4', palette='#4a2c24 #a43c26 #41673a #7c5706 #3f5e91 #87487c #286769 #6f5a51 #735248 #ae462e #487140 #87600b #496899 #8f5285 #2e7072 #74635c')}


def size():
    """how much larger than usual the desktop shows all letters. Ghostty enlarges the free strips of its window by the same amount, so they are ordered smaller"""
    import subprocess
    try:
        x = float(subprocess.run(['gsettings', 'get', 'org.gnome.desktop.interface', 'text-scaling-factor'], capture_output=True, timeout=3).stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        return 1
    return x if .3 < x < 6 else 1


def sharp():
    """how many points of the screen one point of the desktop has (2 on a very sharp screen). Only GNOME tells it; elsewhere a new window becomes a little larger on such a screen"""
    import subprocess
    at = 'org.gnome.Mutter.DisplayConfig'
    try:
        said = subprocess.run(['gdbus', 'call', '--session', '--dest', at, '--object-path', '/' + at.replace('.', '/'), '--method', at + '.GetCurrentState'], capture_output=True, text=True, timeout=3).stdout
    except (OSError, subprocess.SubprocessError):
        return 1
    return max([1, *(float(x) for x in re.findall(r'\(-?\d+, -?\d+, ([\d.]+), (?:uint32 )?\d+, (?:true|false), \[', said))])


def strips(size_):
    """what stays free for the valley on the right and at the bottom, in the measure of Ghostty: 264 and 224 points of the screen (layout.py), and a little more"""
    return [math.ceil(n * .75 / size_) for n in (264.5, 224.5)]


def own_lines():
    """your own settings of Ghostty, line by line, without the block that belongs to the valley. Files that they mention get their full path"""
    for name in ('config.ghostty', 'config'):
        try:
            with open(f'{TOP}/{name}', errors='replace') as f:
                text = re.sub(MARK, '', f.read())
        except OSError:
            continue
        for line in text.split('\n'):
            m = re.match(r'\s*config-file\s*=\s*"?(\??)"?([^"]+)"?\s*$', line)
            yield f'config-file = {m[1]}{os.path.join(TOP, os.path.expanduser(m[2].strip()))}' if m else line


def own():
    """what you have set yourself: the last value for every word, also from the files that your settings mention"""
    found, queue, seen = {}, [list(own_lines())], set()
    while queue:
        for line in queue.pop(0):
            key, is_, value = (x.strip() for x in line.partition('='))
            if not is_ or key.startswith('#'):
                continue
            value = value[1:-1] if len(value) > 1 and value[0] == value[-1] == '"' else value
            if key != 'config-file':
                found[key] = value
                continue
            path = os.path.join(TOP, value.lstrip('?'))
            if value and path not in seen and len(seen) < 40:
                seen.add(path)
                try:
                    with open(path, errors='replace') as f:
                        queue.append(f.read().split('\n'))
                except OSError:
                    pass
    return found


def window(mine, size_, sharp_):
    """how many letters a new window holds. As many as you have ordered yourself; otherwise so many that it becomes about 1168 x 780 large, but at least 80 x 24. And never so few lines that the valley finds no room:
    the book needs 690 points of the screen in height (layout.py), and with a second tab 34 more. Ghostty counts the free strips (278 x 236) twice on a sharp screen, and forgets the bar on top (46)"""
    try:
        font = float(mine.get('font-size') or 12) / 12 * size_
    except ValueError:
        font = size_
    w, h, ordered = 10 * font, 21 * font, [int(mine.get(x) or 0) if (mine.get(x) or '0').isdigit() else 0 for x in ('window-width', 'window-height')]
    cols, rows = ordered if all(ordered) else (max(80, 890 / w), 24)      # Ghostty only listens if both are there
    high = max(rows * h + 282, 724 / sharp_ + 46)
    return [f'window-width = {max(10, round(cols - 278 * (sharp_ - 1) / w))}', f'window-height = {max(4, math.ceil((high - 236 * sharp_) / h - .01))}']


def small(sharp_=sharp):
    """is the window in which you type too small for the valley? Then so many lines it has to have"""
    import fcntl
    import struct
    import termios
    try:
        rows, cols, x, y = struct.unpack('4H', fcntl.ioctl(1, termios.TIOCGWINSZ, bytes(8)))
    except OSError:
        return 0
    if not (rows and cols and x and y) or y + 236 >= 690 and x + 278 >= 576:
        return 0
    k = sharp_()
    return 0 if y + 236 * k >= 690 and x + 278 * k >= 576 else math.ceil((690 - 236 * k) / (y / rows)) + 1


def colours(mode, plain, run, size_=1, sharp_=1):
    """the part of the terminal's settings that new windows need from the beginning. plain: a window without the valley. size_, sharp_: see size() and sharp()"""
    t, here = THEMES[mode], os.path.dirname(os.path.abspath(__file__))
    out = ['# written by yumeji, and written anew whenever you change something with it. "yumeji undo" takes it all out again']
    out += [f'{k} = {t[k]}' for k in ('background', 'foreground')] + [f'cursor-color = {t["cursor"]}', f'selection-background = {t["select"]}', f'selection-foreground = {t["foreground"]}']
    out += [f'palette = {i}={c}' for i, c in enumerate(t['palette'].split())] + ['window-theme = ghostty', f'window-titlebar-background = {t["background"]}', f'window-titlebar-foreground = {t["foreground"]}', f'gtk-custom-css = {here}/{mode}.css']      # the last one: if your desktop has colours of its own for the bars of windows
    if plain:
        return '\n'.join(out) + '\n'
    # the valley lies in two free strips, on the right and at the bottom. They always stay free, so that never a word lies hidden behind it
    mine, (right, below) = own(), strips(size_)
    out += window(mine, size_, sharp_) + [f'window-padding-x = 10,{right}', f'window-padding-y = 8,{below}', 'window-padding-balance = false', 'window-padding-color = background']
    # nothing may change the numbers of the book on their way to the painting programs. idle.glsl changes nothing, but without a first program Ghostty would not begin to move the next ones
    out += ['background-opacity = 1', 'background-blur = false', 'alpha-blending = linear-corrected', 'custom-shader =', f'custom-shader = {here}/paint/idle.glsl', 'custom-shader-animation = true']
    out += ['background-image-fit = none', 'background-image-position = bottom-right', 'background-image-repeat = false', 'background-image-opacity = 1']
    # every few minutes the valley turns a page of its book. Ghostty would show a message about it each time
    toasts = [x.strip() for x in mine.get('app-notifications', '').split(',') if x.strip() not in ('', 'true', 'config-reload', 'no-config-reload')]
    out += ['app-notifications = ' + ('false' if 'false' in toasts else ','.join(toasts + ['no-config-reload'])), f'config-file = ?{run}/now.conf']
    return '\n'.join(out) + '\n'


def save(k):
    """True: the terminal windows that are open now leave less room than the valley needs"""
    tight = False
    for path, text in ((k.statefile, json.dumps(k.set)), (TOP + '/yumeji.conf', colours(k.set['mode'], False, k.run, k.size, k.sharp))):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        try:
            with open(path) as f:
                old = f.read()
            if old == text:
                continue
            tight |= any(int(a) < b for a, b in zip(re.findall(r'(?m)^window-padding-[xy] = \d+,(\d+)$', old), strips(k.size)))
        except OSError:
            pass
        with open(path + '.new', 'w') as f:
            f.write(text)
        os.replace(path + '.new', path)
    return tight


class Pocket:
    """your settings when no keeper is there"""

    def __init__(self, set_, statefile, run):
        self.set, self.statefile, self.run, self.dream, self.jobs, self.size, self.sharp = set_, statefile, run, None, [], size(), sharp()


def before(pid):
    """was this Ghostty already open when Yumeji was installed?"""
    with open(f'/proc/{pid}/stat') as f:
        born = int(f.read().rsplit(')', 1)[1].split()[19]) / os.sysconf('SC_CLK_TCK')
    with open(os.path.dirname(os.path.abspath(__file__)) + '/since') as f:
        return time.time() - time.clock_gettime(time.CLOCK_BOOTTIME) + born < float(f.read())


def alone(w, run, old=False):
    """no terminal with the valley is open: a scene has to wait, but your settings can be changed. old: this window was open before Yumeji was installed"""
    from keeper import Keeper, START
    k = Pocket(dict(START), CONF + '/yumeji.json', run)
    try:
        with open(k.statefile) as f:
            k.set.update(json.load(f))
    except (OSError, ValueError):
        pass
    for x in ('season', 'hour', 'clock', 'when', 'wall'):
        setattr(k, x, getattr(Keeper, x).__get__(k))
    if is_scene(w):
        return FLOWER + ('Close all Ghostty windows once, then open a new one' if old else 'Open a new Ghostty window') + ', and the valley is there.\n'
    said = answer(k, w)
    return said if w[:1] == [] or w[0] not in SETTINGS or said.startswith('U') else said.rstrip('\n') + ('  (close all Ghostty windows once, and you will see it in the next one)\n' if old else '  (you will see it when you open Ghostty)\n')


def is_scene(w):
    return bool(w) and (w[0] in PLAY or w[0] in COMES or w[0] in ('fireworks', 'quiet', 'rainbow'))


def who(h):
    return 0 if h == 'away' else 1 if h.startswith('alone') else 3 if h.startswith('she_') else 2


def near(v, n, place):
    """can they go there on foot, soon, and without that somebody has to leave or to arrive first?"""
    h, still = v.hub(), not (v.act or v.todo or v.soon or v.fade)
    L = v.way(h, place)
    return still and who(h) == who(place) and all(isinstance(x, str) and who(v.film(bare(x), x[0] == '-').to_) == who(place) for x in L) and sum(v.film(bare(x)).n for x in L) <= 125 and not (n == 'nest' and h == 'sit')


def perform(k, n):
    s, fit = k.season(), STORY[n].get('fit')
    to = s if not fit or n == 'part' or s in fit[0] else PLAY[n]
    late, day, then_ = 20.6 if n == 'lantern' and light(k.hour())['night'] < .5 else None, None, 'evening'
    if n in HERS:      # she needs the sun, and clouds to look at
        late = None if fit[1] <= k.hour() < fit[2] else HERS[n]
        then_ = 'another day' if not late else 'morning' if late < 12 else 'afternoon'
        if n == 'clouds' and (to != s or late or mood(k.when(k.wall())[0]) == 'clear'):
            late, day = late or k.hour(), next(d for d in range(99) if mood(d) == 'towers')
    wet = k.set['rain'] and 'wet' in STORY[n]
    say = WETSAY.get(n, SAY[n]) if wet else SAY[n]

    def go(v):
        v.auto = 1
        if n in HERS:
            return v.call(n)
        x, h = v.storyOf(n), v.hub()
        still = not (v.act or v.todo or v.soon or v.fade)
        if (still and (who(h) == 2 and n in ('lantern', 'picnic') or who(h) == 1 and n == 'lantern' and not WET(h))) or (n == 'lantern' and v.tea(h)):
            v.story(n, True)
        elif near(v, n, x['at']) or (v.raining() and 'wet' not in STORY[n]):
            v.story(n)
        else:
            v.leap(x['at'], ([] if x['at'] == 'away' else [{'stay': .8}]) + x['do'])
    if late and k.set['mode'] == 'day':
        return SAY['day']
    if to == s and not late:
        k.jobs.append(lambda: k.wish(go))
        if k.set['rain'] and not wet:
            say += ' The rain takes a break for it.'
        return say
    c = '_snow' if to == 3 else ''
    x = STORY[n]['snow'] if c and 'snow' in STORY[n] else STORY[n]

    def then(v):
        v.auto = 1
    L = [{'stay': 1.2}] + x['do'][1:] if n in HERS else ([] if x['at'] == 'away' else [{'stay': 1.2}]) + x['do']      # she is already on her way then
    k.jobs.append(lambda: k.blink(lambda: setattr(k, 'dream', (to, late, day)), x['at'], L, then))
    return say + f' For this scene it is {SEASON[to] if to != s else then_} for a while.'


def want(k, x):
    ok, at, say = COMES[x]
    s, h, p = k.season(), k.hour(), k.reel.v.pass_
    text = say(s)

    def go(v):
        v.auto = 1
        if x == 'train' and v.alone(v.hub()) and not WET(v.hub()) and v.ask('train'):
            return
        v.bring(x)
    if ok(h):
        b = math.floor(k.now() / 1.6) - k.shift
        p = (k.reel.tape.get(b) or [{}])[0].get('p')
        wait = p and p['n'] != x and k.now() - k.shift * 1.6 < p['a'] + (REST.get(p['n']) or PASS[p['n']])
        k.jobs.append(lambda: k.wish(go))
        return text + (' It comes as soon as the sky is free again.' if wait else ' It comes in a break of the rain.' if k.set['rain'] and x != 'train' else '')
    if x == 'fire' and k.set['mode'] == 'day':
        return SAY['day']
    k.jobs.append(lambda: k.blink(lambda: setattr(k, 'dream', (s, at, None)), None, (), go))
    return text + ' For this it is another hour for a while.'


def rainbow(k):
    """it needs the sun behind us, and so there is none in the evening and none while the sun is high"""
    s, h, wet = k.season(), k.hour(), k.set['rain']

    def go(v):
        v.auto, v.rain, v.dry, v.arch = 1, 0, 0, v.now + (120 if wet else 80)
    if wet:
        k.set['rain'] = 0
        save(k)
    if 6.6 < h < 15:
        k.jobs.append(lambda: k.wish(go))
        return 'The rain stops, and when the clouds draw away, a rainbow stands over the valley.' if wet else 'Behind the forest it has just rained, and a rainbow stands over the valley.'

    def there(v):
        go(v)
        v.arc = 1
    k.jobs.append(lambda: k.blink(lambda: setattr(k, 'dream', (s, 9.6, None)), None, (), there))
    return 'A rainbow stands over the valley. For this it is morning for a while.'


def describe(k):
    s, w = k.set, k.set['weather']
    if s['calm']:
        return f'{s["mode"]} · calm'
    on = [dict(snow='snow', sakura='sakura', fireflies='fireflies', nosnow='winter without snowfall').get(w, SEASON[k.season()])] + (['rain'] if s['rain'] else []) + [n for n in ('neko', 'sparkle', 'focus') if s[n]]
    return f'{s["mode"]} · ' + ' + '.join(on) + (' · on your own clock' if s['clock'] == 'real' else '')


def helps():
    """all words. A tab stands between a name and what belongs to it: the command makes a table of it"""
    f = lambda name, words, more='': f'{name}\t' + ' '.join(KEY + x + PLAIN for x in words.split()) + (f'  {SOFT}{more}{PLAIN}' if more else '')
    two, her = [n for n in PLAY if n not in HERS], [n for n in PLAY if n in HERS]
    return '\n'.join([
        f('', 'yumeji fireworks', "It all happens by itself. If you can't wait, one word behind the name calls a scene:"), '',
        f('The two', ' '.join(two)), f('Wren alone', ' '.join(her)), f('Passing by', 'train cranes birds flock fireworks rainbow'), f('Weather', 'rain snow sakura fireflies', 'the same word again, and it stops'),
        f('Light', 'night day calm', 'light letters, dark letters, or only your words'), f('Extras', 'neko sparkle focus', 'the cat, stars at your cursor, a fainter picture'),
        f('Time', 'clock', 'a day in the valley lasts four hours, or follows your own clock'), f('', 'quiet', 'nobody comes by themselves until you call the next scene'),
        f('Window', 'wide', 'one window without the valley, with all its width for your words'), f('Yumeji', 'update news undo', 'get the newest version, the weekly look for one, bring back the terminal you had')])


def answer(k, w):
    """what a word does, and what is said about it. The doing comes after the answer: it is put on the list k.jobs"""
    cmd, args, s = (w or [''])[0], w[1:], k.set
    n = 'fire' if cmd in ('fireworks', 'fire') else cmd
    if n in PLAY or n in COMES or n in ('quiet', 'rainbow'):
        if s['calm']:
            s['calm'] = 0
            save(k)
            k.jobs.append(k.fresh)
        if n == 'quiet':
            k.jobs.append(lambda: k.wish(lambda v: setattr(v, 'auto', 0)))
            return FLOWER + 'Quiet. Nobody comes by themselves until you call the next scene.\n'
        return FLOWER + (rainbow(k) if n == 'rainbow' else perform(k, n) if n in PLAY else want(k, n)) + '\n'
    if cmd == 'clock':
        was = dict(s)
        s['clock'] = 'quick' if s['clock'] == 'real' else 'real'
        save(k)
        k.jobs.append(lambda: change(k, was, dict(s)))
        return FLOWER + ('It is as late in the valley as it is where you are now.' if s['clock'] == 'real' else 'A day in the valley lasts four hours now: one of morning, one of day, one of evening, one of night.') + '\n'
    if cmd == 'news':
        if args in (['on'], ['off']):
            s['news'] = int(args == ['on'])
            save(k)
        return FLOWER + (f'Once a week Yumeji asks GitHub whether there is a newer version, and tells you once in a new window. It sends nothing about you. {KEY}yumeji news off{PLAIN} stops that.' if s['news'] else f'Yumeji does not look for newer versions by itself. {KEY}yumeji update{PLAIN} looks now, and {KEY}yumeji news on{PLAIN} brings the weekly look back.') + '\n'
    if cmd not in SETTINGS:
        lost = ''.join(c for c in cmd if c.isprintable())[:20]      # a word that is none of these
        return (f'{FLOWER}I do not know "{lost}". These are the words I know:\n' if lost and lost != 'help' else '') + HEART + describe(k) + '\n\n' + helps() + '\n'
    word = args[0] if args else ''
    if word not in ('', 'on', 'off') or len(args) > 1:
        return f'Usage: yumeji {cmd}, or yumeji {cmd} on, or yumeji {cmd} off\n'
    was, season, extra = dict(s), k.season(), ''
    flip = lambda now: word == 'on' or (word == '' and not now)
    if cmd in ('snow', 'sakura', 'fireflies', 'rain', 'neko', 'sparkle') and s['calm']:      # after calm the same word always means on
        s['calm'] = 0
        word = word or 'on'
    if cmd == 'snow':      # in the cold months it snows by itself. As long as it rains, no snow is to be seen: then the word means that it shall snow instead
        real = (k.clock()[1] + 3) % 4 == 3
        on = flip(not s['rain'] and (s['weather'] == 'snow' or (s['weather'] == '' and real)))
        s['weather'] = 'snow' if on and not real else '' if on or not real else 'nosnow'
        s['rain'] = 0 if on else s['rain']
    elif cmd in ('sakura', 'fireflies'):
        on = flip(s['weather'] == cmd and not (cmd == 'fireflies' and s['rain']))
        s['weather'] = cmd if on else '' if s['weather'] == cmd else s['weather']
        s['rain'] = 0 if on and cmd == 'fireflies' else s['rain']      # they hide from the rain
        if s['weather'] == 'fireflies' and s['mode'] == 'day':
            s['mode'], extra = 'night', '  (they only glow in the dark, so I switched to night)'
    elif cmd in ('rain', 'neko', 'sparkle', 'focus'):
        s[cmd] = int(flip(s[cmd]))
        if cmd == 'rain' and s['rain'] != was['rain'] and not was['calm'] and getattr(k, 'reel', None):
            extra = '  (dark clouds are coming over the mountain)' if s['rain'] else '  (the clouds are moving on)'
    elif cmd == 'calm':
        s['calm'] = int(word == 'on' or (word == '' and not s['calm']))
    elif cmd in ('night', 'day'):
        s['mode'] = cmd if word != 'off' else 'day' if cmd == 'night' else 'night'
        if s['mode'] == 'day' and s['weather'] == 'fireflies':
            s['weather'] = ''
    if s != was:
        save(k)
        k.jobs.append(lambda: change(k, was, dict(s)))
    return HEART + describe(k) + extra + '\n'


def change(k, was, new):
    """brings a changed setting into the picture"""
    s, differs = k.set, {x for x in new if new[x] != was[x]}
    if new['calm'] or was['calm']:
        return k.hide() if new['calm'] else k.fresh()
    if differs & {'weather', 'mode', 'clock'}:
        old = {x: was[x] for x in ('weather', 'rain', 'mode', 'clock')}
        s.update(old)
        season, hour = k.season(), k.hour()
        s.update(new)
        dream, k.dream = k.dream, None
        other = 'clock' in differs or k.season() != season or light(k.hour())['book'] != light(hour)['book'] or abs(light(k.hour())['night'] - light(hour)['night']) > .15
        if other:      # another season or another light: it changes behind the closed lid, like an eye
            k.dream = dream
            s.update(old)
            if 'mode' in differs:      # and the colours of your words with it: until then the terminal keeps the old ones
                save(k)
            return k.blink(lambda: (s.update(new), save(k), k.wake()))
        if 'weather' in differs or 'rain' in differs:
            return k.wish(lambda v: (setattr(v, 'snow', 0 if new['weather'] == 'nosnow' else 1), setattr(v, 'rain', new['rain']), setattr(v, 'dry', 0)))
        return k.turn_page()
    if 'rain' in differs:
        return k.wish(lambda v: (setattr(v, 'rain', new['rain']), setattr(v, 'dry', 0)))
    if 'neko' in differs:
        def cat(v):
            t = v.now + .42      # they dissolve for a moment, and the cat is there or gone
            v.nocat = [min(v.nocat[0], t), t] if new['neko'] else [t, 1e12]
            if v.hub() != 'away' and not v.act and not v.fade:
                v.soon, v.fade = None, dict(a=v.now, to=v.hub())
        return k.wish(cat)
    k.show(k.reel.v.season)
