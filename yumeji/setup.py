# setup.py install | undo   puts Yumeji into your terminal, or a newer one in its place, and takes it out again. install.sh and the command "yumeji" call it.
# It only works in your home folder: the program (~/.local/lib/yumeji), the command (~/.local/bin/yumeji), your choices (~/.config/yumeji.json), one file with settings for Ghostty,
# and a marked block at the end of two files of yours: Ghostty's settings and the start file of your shell. How both were before lies in ~/.local/share/yumeji/before
import json
import os
import pwd
import re
import shutil
import signal
import socket
import subprocess
import sys
import time

HOME = os.path.expanduser('~')
CONF = os.environ.get('XDG_CONFIG_HOME') or HOME + '/.config'
RUN = (os.environ.get('XDG_RUNTIME_DIR') or f'/run/user/{os.getuid()}') + '/yumeji'
LIB, LINK, NOTES, TOP = HOME + '/.local/lib/yumeji', HOME + '/.local/bin/yumeji', HOME + '/.local/share/yumeji', CONF + '/ghostty'
SERVICE = 'app-com.mitchellh.ghostty.service'
DROP = f'{CONF}/systemd/user/{SERVICE}.d/yumeji.conf'
FISH = CONF + '/fish/conf.d/yumeji.fish'
MARK = r'\n?# >>> yumeji\n(?s:.*?)# <<< yumeji\n'
HEART, KEY, SOFT, PLAIN = ('\x1b[35m♡\x1b[0m ', '\x1b[33m', '\x1b[90m', '\x1b[0m') if sys.stdout.isatty() else ('♡ ', '', '', '')
GHOSTTY = '\n# >>> yumeji\n# the valley behind your words. "yumeji undo" takes it out again\nconfig-file = ?yumeji.conf\n# <<< yumeji\n'
SHELL = '\n# >>> yumeji\nif [[ $- == *i* && ( ${TERM_PROGRAM:-} == ghostty || ${TERM:-} == xterm-ghostty ) && -r ~/.local/lib/yumeji/shell/yumeji.NAME ]]; then . ~/.local/lib/yumeji/shell/yumeji.NAME; fi\n# <<< yumeji\n'
FISHY = '# yumeji: the valley behind your words. "yumeji undo" takes this file away again\nif status is-interactive; and test "$TERM_PROGRAM" = ghostty -o "$TERM" = xterm-ghostty; and test -r ~/.local/lib/yumeji/shell/yumeji.fish\n    source ~/.local/lib/yumeji/shell/yumeji.fish\nend\n'


def fold(text):
    """long sentences go on in the next line at a space, not in the middle of a word"""
    wide, seen, out = shutil.get_terminal_size((100, 24)).columns, lambda x: len(re.sub(r'\x1b\[[0-9;]*m', '', x)), []
    for line in text.split('\n'):
        row = None
        for word in line.split(' '):
            if row and row.strip() and wide > 40 and seen(row) + 1 + seen(word) > wide:
                out.append(row.rstrip())
                row = '  ' + word
            else:
                row = word if row is None else row + ' ' + word
        out.append(row.rstrip())
    return '\n'.join(out)


def tilde(path):
    return '~' + path[len(HOME):] if path.startswith(HOME + '/') else path


def read(path):
    try:
        with open(path, errors='surrogateescape') as f:
            return f.read()
    except OSError:
        return None


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', errors='surrogateescape') as f:
        f.write(text)


def said(*a, **more):
    """what a program answers"""
    try:
        x = subprocess.run(a, capture_output=True, text=True, errors='replace', timeout=20, stdin=subprocess.DEVNULL, **more)
        return x.returncode, x.stdout + x.stderr
    except (OSError, subprocess.SubprocessError) as e:
        return 1, str(e)


# ---- your files
def settings():
    """the file with your settings for Ghostty. The name of the older ones has no ending"""
    names = [f'{TOP}/config.ghostty', f'{TOP}/config']
    return next((x for x in names if os.path.exists(x)), names[0])


def shells(own):
    """the start files that shall tell the valley about new windows: for the shell that Ghostty opens, and for the others that you have set up. And the name of the shell that it opens"""
    command = (own.get('command', '').split(':', 1)[-1].split() or [''])[0].strip('"')
    opens = os.path.basename(command or os.environ.get('SHELL') or pwd.getpwuid(os.getuid()).pw_shell or 'sh')
    zsh = (os.environ.get('ZDOTDIR') or HOME) + '/.zshrc'
    return [(n, path) for n, path, there in (('bash', HOME + '/.bashrc', HOME + '/.bashrc'), ('zsh', zsh, zsh), ('fish', FISH, CONF + '/fish')) if n == opens or os.path.exists(there)], opens


def blocks():
    """every file with a block of ours in it"""
    zsh = {HOME + '/.zshrc', (os.environ.get('ZDOTDIR') or HOME) + '/.zshrc'}
    noted = [x['path'] for x in notes().get('files', [])]
    return [x for x in dict.fromkeys([f'{TOP}/config.ghostty', f'{TOP}/config', HOME + '/.bashrc', *zsh, *noted]) if x != FISH and re.search(MARK, read(x) or '')]


def notes():
    try:
        return json.loads(read(NOTES + '/notes.json') or '{}')
    except ValueError:
        return {}


# ---- the program that is running
def ask(text):
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(3)
            s.connect(RUN + '/door')
            s.sendall(text.encode())
            s.shutdown(socket.SHUT_WR)
            out = b''
            while True:
                x = s.recv(4096)
                if not x:
                    return out.decode()
                out += x
    except OSError:
        return None


def stop():
    """the keeper goes. Gives the windows that it has looked after"""
    pid = (read(RUN + '/lock') or '').strip()
    if not pid.isdigit() or 'yumeji/keeper.py' not in (read(f'/proc/{pid}/cmdline') or ''):
        return []
    try:
        windows = json.loads(ask('leave') or '[]')
    except ValueError:
        windows = []
    for i in range(30):
        if not os.path.exists(f'/proc/{pid}'):
            break
        if i == 15:
            os.kill(int(pid), signal.SIGTERM)
        time.sleep(.1)
    return windows


def start(windows):
    """a new keeper for these windows. True: it answers"""
    for i, (pid, tty) in enumerate(windows):
        subprocess.Popen([sys.executable, '-IS', LIB + '/keeper.py', str(pid), tty or '-'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, cwd='/')
        for _ in range(60 if not i else 1):
            time.sleep(.1)
            if ask('say'):
                break
        else:
            return False
    return True


def reload():
    """every open Ghostty of yours reads its settings again"""
    for p in filter(str.isdigit, os.listdir('/proc')):
        try:
            if os.stat(f'/proc/{p}').st_uid != os.getuid() or not (read(f'/proc/{p}/comm') or '').startswith(('ghostty', '.ghostty')) or f'\0HOME={HOME}\0' not in '\0' + (read(f'/proc/{p}/environ') or ''):
                continue
            heard = int(re.search(r'SigCgt:\s*(\w+)', read(f'/proc/{p}/status'))[1], 16)
            if heard >> (signal.SIGUSR2 - 1) & 1:      # never to a program that does not listen for it: it would end
                os.kill(int(p), signal.SIGUSR2)
        except (OSError, TypeError):
            pass


# ---- the little helper
def helper(folder):
    """builds gentle.so from gentle.c, if there is a compiler. It lets the valley rest between two pictures, and gives later windows their full size. None: it is there; otherwise what is missing"""
    cc = next((x for x in ('cc', 'gcc', 'clang') if shutil.which(x)), None)
    if not cc:
        return 'compiler'
    lib = folder + '/gentle.so'
    code, text = said(cc, '-O2', '-shared', '-fPIC', '-o', lib, folder + '/gentle.c')
    if code or not os.path.exists(lib):
        return 'compiler'
    if said('ghostty', '+version', env=dict(os.environ, LD_PRELOAD=lib)) != said('ghostty', '+version'):
        os.remove(lib)
        return 'ghostty'
    return None


def service():
    """a note for the service with which the desktop starts Ghostty: it shall load the helper"""
    if not any(os.path.exists(f'{x}/systemd/user/{SERVICE}') for x in ('/usr/share', '/usr/lib', '/usr/local/share', '/usr/local/lib', '/etc', '/run/current-system/sw/share', HOME + '/.local/share', CONF)):
        return False
    write(DROP, '# written by yumeji, "yumeji undo" takes it out again\n[Service]\nEnvironment="LD_PRELOAD=%h/.local/lib/yumeji/gentle.so"\n')
    said('systemctl', '--user', 'daemon-reload')
    return True


# ---- in
def install(version=None, with_helper=True):
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, here)
    sys.dont_write_bytecode = True
    import words
    had, note = os.path.isfile(LIB + '/since'), notes()
    if os.path.exists(HOME + '/.local/lib/night-garden/keeper.py') and re.search('# >>> night-garden', read(settings()) or ''):
        sys.exit(fold('The forerunner of Yumeji, "night garden", is still in your terminal. Take it out first with: garden undo'))
    if os.path.lexists(LINK) and os.path.realpath(LINK) != os.path.realpath(LIB + '/yumeji'):
        sys.exit(fold(f'{tilde(LINK)} is another program. I do not touch it and stop here.'))
    conf, own = settings(), words.own()
    files, opens = shells(own)
    if opens not in ('bash', 'zsh', 'fish'):
        sys.exit(fold(f'Yumeji can talk to bash, zsh and fish so far, but your Ghostty opens {opens}. I stop here, nothing has changed.'))
    for _, path in [('', conf), *files]:
        if os.path.exists(path) and not os.access(path, os.W_OK):
            sys.exit(fold(f'I may not write into {tilde(path)}. If another tool writes this file for you, Yumeji cannot be installed like this. Nothing has changed.'))
    checked = said('ghostty', '+validate-config')[0]
    # 1. the program, beside the old one if there is one
    new, old = LIB + '.new', LIB + '.old'
    for x in (new, old):
        shutil.rmtree(x, ignore_errors=True)
    shutil.copytree(here, new, ignore=shutil.ignore_patterns('__pycache__', '*.so', 'since'))
    if version:
        write(new + '/VERSION', version + '\n')
    os.chmod(new + '/yumeji', 0o755)
    note['helper'] = with_helper and note.get('helper', True)
    lacks = helper(new) if note['helper'] else 'wish'
    said(sys.executable, '-IS', '-m', 'compileall', '-q', new)
    same = had and read(LIB + '/layout.py') == read(new + '/layout.py')      # the free strips are as wide as before: open windows can stay
    write(new + '/since', read(LIB + '/since') if same else str(time.time()))
    # 2. notes about your files, once
    if not had:
        shutil.rmtree(NOTES + '/before', ignore_errors=True)
        note['files'] = []
    for name, path in [('settings', conf), *files]:
        if not any(x['path'] == path for x in note['files']):
            note['files'].append({'name': name, 'path': path, 'new': not os.path.exists(path)})
            if os.path.exists(path):
                os.makedirs(NOTES + '/before', exist_ok=True)
                shutil.copyfile(path, f'{NOTES}/before/{name}')
    write(NOTES + '/notes.json', json.dumps(note, indent=1))
    if not os.path.exists(NOTES + '/news.json'):
        write(NOTES + '/news.json', json.dumps({'looked': time.time()}))
    # 3. one takes the place of the other
    windows = stop() if had else []
    if os.path.isdir(LIB):
        os.rename(LIB, old)
    os.rename(new, LIB)
    if had and same and windows and not start(windows):
        stop()
        os.rename(LIB, new)
        os.rename(old, LIB)
        shutil.rmtree(new, ignore_errors=True)
        start(windows)
        sys.exit(fold('The new Yumeji did not wake up here, so the old one is back in its place. Please tell me about it: https://github.com/AmirAliSalmani/Yumeji/issues'))
    shutil.rmtree(old, ignore_errors=True)
    # 4. your choices, the command, the blocks
    from keeper import START
    choice = dict(START)
    try:
        choice.update(json.loads(read(CONF + '/yumeji.json') or '{}'))
    except ValueError:
        pass
    sys.modules['words'].__file__ = LIB + '/words.py'      # the paths in the settings lead to the program, not to the folder it was unpacked in
    words.save(words.Pocket(choice, CONF + '/yumeji.json', RUN))
    os.makedirs(os.path.dirname(LINK), exist_ok=True)
    if not os.path.lexists(LINK):
        os.symlink('../lib/yumeji/yumeji', LINK)
    for name, path in [('', conf), *files]:
        if name == 'fish':
            write(path, FISHY)
        elif not re.search(MARK, read(path) or ''):
            text = read(path) or ''
            write(path, text + ('' if not text or text.endswith('\n') else '\n') + (SHELL.replace('NAME', name) if name else GHOSTTY))
    if lacks:
        if os.path.exists(DROP):
            os.remove(DROP)
    else:
        service()
    if checked == 0:      # your settings were fine before: are they still?
        code, text = said('ghostty', '+validate-config')
        if code:
            print(fold('Ghostty does not like the new settings, so I take everything back:\n' + text))
            undo()
            sys.exit(1)
    v = (read(LIB + '/VERSION') or '').strip()
    if had:
        print(fold(f'{HEART}Yumeji {v} is in your terminal.' + ('' if same else ' Close all Ghostty windows once, then open a new one.')))
    else:
        print(fold(f'{HEART}Yumeji {v} is in your terminal. {KEY}Close all Ghostty windows once, then open a new one.{PLAIN}\n\n  {KEY}yumeji{PLAIN}            shows all its words\n  {KEY}yumeji fireworks{PLAIN}  is a good first one\n  {KEY}yumeji undo{PLAIN}       brings back the terminal you had\n'))
        print(fold(f'{SOFT}  Changed: {", ".join(tilde(p) for _, p in [("", conf), *files])}{PLAIN}'))
    if lacks == 'compiler' and not had:
        print(fold(f'{SOFT}  There is no C compiler here, so one small helper was left out. Everything works without it, but the valley needs about twice as much of the graphics chip, and windows opened with Ctrl+Shift+N start too small for it. If you want the helper: install gcc, then run this again.{PLAIN}'))


# ---- out
def undo():
    if not os.path.isdir(LIB) and not blocks():
        sys.exit(fold('Yumeji is not installed here.'))
    note, rest = notes(), []
    stop()
    for path in blocks():
        text = re.sub(MARK, '', read(path), count=1)
        if not text.strip() and any(x['path'] == path and x['new'] for x in note.get('files', [])):
            os.remove(path)      # there was none before
        else:
            write(path, text)
    for x in (FISH, TOP + '/yumeji.conf', CONF + '/yumeji.json', DROP, LINK):
        if os.path.lexists(x):
            os.remove(x)
    try:
        os.rmdir(os.path.dirname(DROP))
    except OSError:
        pass
    if shutil.which('systemctl'):
        said('systemctl', '--user', 'daemon-reload')
    for x in note.get('files', []):
        before, now = read(f'{NOTES}/before/{x["name"]}'), read(x['path'])
        if x['new'] or before is None or now == before:
            continue
        if now is not None and now.rstrip('\n') == before.rstrip('\n'):
            write(x['path'], before)      # to the last byte
        else:
            rest.append(tilde(x['path']))
    reload()
    for x in (LIB, LIB + '.old', LIB + '.new', RUN, NOTES):
        shutil.rmtree(x, ignore_errors=True)
    print(fold(f'{HEART}Yumeji is out of your terminal, and nothing of it is left. Close all Ghostty windows once, so that they get their old size.'))
    if rest:
        print(fold(f'{SOFT}  You have changed {" and ".join(rest)} yourself since then. Those changes stay.{PLAIN}'))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['undo']:
        undo()
    elif a[:1] == ['install']:
        install(a[a.index('--version') + 1] if '--version' in a else None, '--no-helper' not in a)
    else:
        sys.exit('setup.py install | undo')
