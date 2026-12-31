# try.py   installs Yumeji into a throwaway home folder, opens every shell that is here (bash, zsh, fish) in a pretended Ghostty, updates it from a pretended GitHub, takes it out again and compares every file.
# It needs no screen and no net. GitHub runs it on several Linux systems after every change (.github/workflows/try.yml).      python3 tests/try.py
import glob
import http.server
import io
import json
import os
import pty
import re
import select
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROMPT = b'\x1b]4;200;rgb:'      # the message to the window, at every prompt
bad = 0


def check(what, ok, more=''):
    global bad
    bad += not ok
    print(('ok   ' if ok else 'NOT  ') + what + ('' if ok else f'\n{more}'), flush=True)


def put(path, text, mode=0o644):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        f.write(text)
    os.chmod(path, mode)


def files():
    out = {}
    for d, _, names in os.walk(home):
        for n in names:
            p = os.path.join(d, n)
            out[os.path.relpath(p, home)] = os.readlink(p) if os.path.islink(p) else open(p, 'rb').read()
    return {k: v for k, v in out.items() if not re.search(r'history|\.cache|fish_variables|/fish/generated|\.zcompdump|\.local/state|\.local/share/fish', k)}


def moment(text):
    """the message in the faintest bits of ten colours: when was this window opened? None if the check sum is wrong"""
    v = []
    for i, m in enumerate(re.findall(r'2\d\d;rgb:(\w\w)/(\w\w)/(\w\w)', text)[:10]):
        r, g, b = (int(x, 16) for x in m)
        v.append(r & 3 | (g & 3) << 2 | (b & 3) << 4)
    if len(v) < 10 or 677 + sum(x * (i * 5 + 3) for i, x in enumerate(v[:8])) & 4095 != v[8] << 6 | v[9]:
        return None
    return sum(x << 30 - 6 * i for i, x in enumerate(v[:6])) / 16


def talk(shell, lines):
    """opens a shell in the pretended Ghostty, types these lines and gives back everything that came to the screen"""
    pid, fd = pty.fork()
    if not pid:
        os.chdir(home)
        os.execve(tools + '/ghostty', ['ghostty'], dict(env, OPEN=shell, SHELL=shell))
    out, lines, end, last, prompts = b'', [*lines, 'exit'], time.time() + 60, time.time(), 0
    while time.time() < end:
        if select.select([fd], [], [], .1)[0]:
            try:
                x = os.read(fd, 65536)
            except OSError:
                break
            if not x:
                break
            out, last = out + x, time.time()
            if b'\x1b[c' in x or b'\x1b[0c' in x:      # fish asks what kind of terminal this is
                os.write(fd, b'\x1b[?62;22c')
        elif lines and out.count(PROMPT) > prompts and time.time() > last + .3:      # the next prompt is there, and it is quiet
            prompts = out.count(PROMPT)
            os.write(fd, lines.pop(0).encode() + b'\r')
            last = time.time()
    else:
        os.kill(pid, 9)
    os.waitpid(pid, 0)
    return out.decode(errors='replace')


def release(tag, keeper=None):
    """the pretended GitHub offers this folder as a new release"""
    def file(t):
        t.uid = t.gid = 0
        return None if re.search(r'/(\.git|docs|__pycache__)(/|$)', t.name) else t
    x = io.BytesIO()
    with tarfile.open(fileobj=x, mode='w:gz', compresslevel=1) as t:
        t.add(copy, 'Yumeji-' + tag[1:], filter=file)
        if keeper is not None:
            i = tarfile.TarInfo(f'Yumeji-{tag[1:]}/yumeji/keeper.py')
            i.size = len(keeper)
            t.addfile(i, io.BytesIO(keeper))
    offer.update(tag=tag, name=f'Yumeji {tag[1:]}: something new', file=x.getvalue())


class Hub(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        p, code, head, body = self.path, 200, {}, b''
        if p.startswith('/repos/'):
            body = json.dumps({'tag_name': offer['tag'], 'name': offer['name']}).encode()
        elif p.endswith('/releases/latest'):
            code, head = 302, {'Location': p[:-6] + 'tag/' + offer['tag']}
        elif p.endswith('.tar.gz'):
            code, body = (200, offer['file']) if offer['tag'] in p else (404, b'')
        self.send_response(code)
        for k, v in {**head, 'Content-Length': str(len(body))}.items():
            self.send_header(k, v)
        self.end_headers()
        if self.command == 'GET':
            self.wfile.write(body)
    do_HEAD = do_GET

    def log_message(self, *a):
        pass


base = tempfile.mkdtemp(prefix='yumeji-try-')
home, tools, copy, offer = base + '/home', base + '/tools', base + '/copy', {}
hub = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Hub)
threading.Thread(target=hub.serve_forever, daemon=True).start()
web = f'http://127.0.0.1:{hub.server_port}/'
shutil.copytree(TOP, copy, ignore=shutil.ignore_patterns('.git', 'docs', '__pycache__'))
for name in ('install.sh', 'yumeji/news.py'):
    s = open(f'{copy}/{name}').read()
    put(f'{copy}/{name}', re.sub(r'https://(api\.)?github\.com/(?=repos/|AmirAliSalmani/Yumeji$|AmirAliSalmani/Yumeji\')', web, s, flags=re.M), 0o755)
put(tools + '/ghostty', '#!/bin/sh\ncase ${1:-} in +version) echo "Ghostty 1.3.1"; exit ;; +*) exit ;; esac\ntrap : USR2\n"$OPEN" -i\nexit 0\n', 0o755)
os.makedirs(base + '/run', mode=0o700)
env = {k: v for k, v in os.environ.items() if not re.match('XDG_|YUMEJI|ZDOTDIR|WAYLAND|DISPLAY|DBUS|GHOSTTY|TMUX|SHLVL', k)}
env.update(HOME=home, PATH=f'{tools}:/usr/local/bin:/usr/bin:/bin', XDG_RUNTIME_DIR=base + '/run', TERM='xterm-ghostty', TERM_PROGRAM='ghostty', LC_ALL='C.UTF-8')
shells = {n: shutil.which(n, path=env['PATH']) for n in ('bash', 'zsh', 'fish')}
put(home + '/.bashrc', "# mine\nPS1='\\w$ '\nHISTFILE=\nalias ll='ls -l'\n")
put(home + '/.config/ghostty/config', '# mine\nfont-size = 11\nkeybind = ctrl+t=new_tab')      # no line break at the end
if shells['zsh']:
    put(home + '/.zshrc', "# mine\nPS1='%~$ '\n")
if shells['fish']:
    put(home + '/.config/fish/config.fish', '# mine\nset -g fish_greeting\nfunction fish_prompt; echo -n "$PWD\\$ "; end\n')
env['SHELL'] = next(filter(None, shells.values()))
before = files()
print(f'here are: {", ".join(n for n, p in shells.items() if p)}; Python {sys.version.split()[0]}; compiler: {shutil.which("cc") or "none"}')


def run(*a, **more):
    x = subprocess.run(a, env=env, cwd=home, capture_output=True, text=True, **more)
    return x.returncode, x.stdout + x.stderr


try:
    release('v1.0')
    code, text = run('sh', '-c', f'cat "{copy}/install.sh" | bash')      # like "curl ... | bash"
    check('installing through the one line', code == 0 and 'Yumeji 1.0 is in your terminal' in text, text)
    check('and it says that everything happens by itself', text.rstrip().endswith("The words are only for the moments when you can't wait."), text)
    after = files()
    check('your own lines are untouched', all(after[k].startswith(v) for k, v in before.items()), sorted(after))
    code, text = run('bash', copy + '/install.sh')
    check('installing a second time changes none of your files', code == 0 and 'moments' not in text and all(after[k] == files()[k] for k in before), text)
    code, text = run('sh', home + '/.local/bin/yumeji')
    check('yumeji alone shows all the words', code == 0 and 'It all happens by itself' in text and all(re.search(rf'\b{x}\b', text) for x in ('picnic', 'sketch', 'fireworks', 'rain', 'calm', 'quiet', 'undo')), text)
    say = {'bash': 'echo pid=$$', 'zsh': 'echo pid=$$', 'fish': 'echo pid=$fish_pid'}
    for name, path in shells.items():
        if not path:
            print(f'     {name} is not here')
            continue
        put(home + '/.local/share/yumeji/news', 'a line about something new\n')
        t = time.clock_gettime(time.CLOCK_BOOTTIME)
        text = talk(path, [say[name], 'yumeji version', 'yumeji hug', 'yumeji news'])
        m = moment(text)
        check(f'{name}: the window knows when it was opened', m is not None and -.2 < m - t < 1.5, f'{m} {t}\n{text!r}')
        check(f'{name}: and hears it again at every prompt', text.count(PROMPT.decode()) >= 5, repr(text))
        check(f'{name}: the news is told once', text.count('a line about something new') == 1 and not os.path.exists(home + '/.local/share/yumeji/news'), repr(text))
        check(f'{name}: the command and its keeper answer', 'Yumeji 1.0' in text and 'she disappears in his arms' in text and 'Once a week Yumeji asks GitHub' in text, repr(text))
        if name == 'bash':      # zsh and fish use clock.sh instead
            for sh in dict.fromkeys(os.path.realpath(x) for x in map(shutil.which, ('sh', 'dash', 'bash', 'busybox')) if x):
                x = talk(path, ['clear; echo NOW; ' + sh + ' sh' * sh.endswith('busybox') + ' ~/.local/lib/yumeji/shell/clock.sh $$; echo DONE'])
                a, b = moment(x), moment(x.split('NOW\r\n')[-1].split('DONE')[0])
                check(f'clock.sh tells the same as yumeji.bash in {os.path.basename(sh)}', a is not None and a == b, f'{a} {b}\n{x!r}')
        check(f'{name}: no complaints', not re.search('not found|rror|Traceback|unexpected|Unknown', re.sub(r'\x1b\][^\x1b\x07]*(\x1b\\|\x07)', '', text)), repr(text))
    trouble = base + '/run/yumeji/trouble'
    check('the keeper had no trouble', not os.path.exists(trouble), os.path.exists(trouble) and open(trouble).read())
    shell = env['SHELL']
    release('v1.1')
    text = talk(shell, ['yumeji rain', 'yumeji update', 'yumeji version', 'yumeji hug'])
    choice = json.load(open(home + '/.config/yumeji.json'))
    check('an update comes and keeps your choices', 'Yumeji 1.1 is in your terminal' in text and 'umbrella' in text and choice['rain'] == 1, repr(text) + str(choice))
    release('v1.2', b'raise SystemExit("broken on purpose")\n')
    text = talk(shell, ['yumeji update', 'yumeji version', 'yumeji hug'])
    check('a broken update leaves the old version in place', 'the old one is back in its place' in text and 'Yumeji 1.1\r\n' in text and 'umbrella' in text, repr(text))
    offer['file'] = offer['file'][:2000000]
    code, text = run('sh', home + '/.local/bin/yumeji', 'update')
    check('a torn file changes nothing', code != 0 and 'stays as it is' in text and run('sh', home + '/.local/bin/yumeji', 'version')[1] == 'Yumeji 1.1\n', text)
    code, text = run('sh', home + '/.local/bin/yumeji', 'undo')
    now = files()
    check('undo brings every file back as it was', code == 0 and now == before, text + str([k for k in {*now, *before} if now.get(k) != before.get(k)]))
    left = [x for x in glob.glob('/proc/[0-9]*/cmdline') if home.encode() in open(x, 'rb').read()] if not time.sleep(.5) else []
    check('and no program of ours is left running', not left, left)
finally:
    subprocess.run(['pkill', '-f', home + '/.local/lib/yumeji/keeper.py']) if shutil.which('pkill') else None
    shutil.rmtree(base, ignore_errors=True)


def coins(name):      # the addresses for a coin in the lake
    path = os.path.join(TOP, name)
    text = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
    return re.findall(r'(?<![\w/+])(?:bc1[a-z0-9]{39}|0x[0-9A-Fa-f]{40}|[1-9A-HJ-NP-Za-km-z]{43,44})(?![\w/+=])', text)


if os.path.exists(os.path.join(TOP, 'docs/index.html')):
    here, there = coins('README.md'), coins('docs/index.html')
    check('front page and web page name the same addresses for a coin', here == there, f'README.md: {here}\ndocs/index.html: {there}')
    import codes
    other = codes.wrong(TOP, here)
    check('and the codes to scan say exactly these addresses', len(here) == 3 and not other, other)
print('everything is fine' if not bad else f'{bad} things are not right')
sys.exit(bad > 0)
