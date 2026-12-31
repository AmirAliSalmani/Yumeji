# command.py WORD   brings your wish to the valley behind the terminal and prints its answer
import os
import re
import socket
import subprocess
import sys
import time

HOME = os.path.expanduser('~')
RUN = (os.environ.get('XDG_RUNTIME_DIR') or f'/run/user/{os.getuid()}') + '/yumeji'
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import words      # noqa: E402

NONE = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def wide():
    """a window without the valley, with its whole width for your words: your own settings in the colours of the valley, without its picture"""
    import json
    try:
        with open(words.CONF + '/yumeji.json') as f:
            mode = json.load(f).get('mode', 'night')
    except (OSError, ValueError):
        mode = 'night'
    os.makedirs(RUN, mode=0o700, exist_ok=True)
    with open(RUN + '/wide.conf', 'w') as f:      # yours first. Ghostty reads the files that others call for at the very end, so ours is one of them
        f.write('\n'.join(words.own_lines()) + f'\nconfig-file = {RUN}/plain.conf\n')
    with open(RUN + '/plain.conf', 'w') as f:      # a program of its own, because windows of one Ghostty share their settings
        f.write(words.colours(mode, True, RUN) + 'custom-shader =\nbackground-image =\ngtk-single-instance = false\n')
    env = {k: v for k, v in os.environ.items() if k != 'SHLVL'}      # it greets you like every new terminal
    try:
        subprocess.Popen(['ghostty', '--gtk-single-instance=false', '--config-default-files=false', f'--config-file={RUN}/wide.conf'], env=dict(env, YUMEJI='off'), **NONE)
    except OSError:
        print('I cannot find the program ghostty.')


def table(text, wide):
    """long sentences go on in the next line at a space, not in the middle of a word. A tab stands between a name and what belongs to it: they become two columns"""
    seen, out = lambda x: len(re.sub(r'\x1b\[[0-9;]*m', '', x)), []
    for line in text.split('\n'):
        name, tab, rest = line.partition('\t')
        row, gap = (f'  {name:<12}', ' ' * 14) if tab else ('', '  ' if '♡' in line or '✿' in line else '      ')
        first = True
        for word in (rest if tab else line).split(' '):
            if not first and wide > 40 and seen(row) + 1 + seen(word) > wide:
                out.append(row)
                row, first = gap, True
            row += word if first else ' ' + word
            first = False
        out.append(row)
    return '\n'.join(x.rstrip() for x in out)


def ask(text):
    """hands your words to the keeper and brings back its answer; None: nobody is there"""
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(4)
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


def terminal():
    """the Ghostty in which you typed the command: its number, the number of the shell in it, and whether it is older than Yumeji. None: it is another terminal, or the window without the valley"""
    p, below = os.getppid(), 0
    if os.environ.get('YUMEJI') == 'off':
        return None
    try:
        while p > 1:
            with open(f'/proc/{p}/stat') as f:
                name, _, x = f.read().partition('(')[2].rpartition(')')
            if name.startswith(('ghostty', '.ghostty')):
                return p, below, words.before(p)
            p, below = int(x.split()[1]), p
    except (OSError, ValueError):
        pass
    return None


def main():
    args = [x for x in ' '.join(sys.argv[1:]).split() if x not in ('-h', '--help')]
    word = args[0] if args else ''
    if word in ('version', '--version', '-V'):
        with open(HERE + '/VERSION') as f:
            return print('Yumeji', f.read().strip())
    if word == 'wide':
        return wide()
    if word == 'update':
        import news
        return news.update()
    if word == 'undo':
        import setup
        return setup.undo()
    text, here = ' '.join(['say', *args])[:300], None
    out = ask(text)
    if out is None:
        here = terminal()
        if here and not here[2]:      # the valley is there, but its keeper is gone: this wakes a new one
            subprocess.Popen([sys.executable, '-IS', HERE + '/keeper.py', str(here[0]), str(here[1])], **NONE)
            for _ in range(30):
                time.sleep(.1)
                out = ask(text)
                if out is not None:
                    break
    if out is None:      # no terminal with the valley is open: only your settings can be changed
        out = words.alone(args, RUN, bool(here and here[2]))
    if sys.stdout.isatty():
        lines = words.small() if (here or terminal()) else 0
        if lines:
            out += f'{words.FLOWER}This window is too small for the valley. Make it larger, to about {lines} lines, and it appears.\n'
        return sys.stdout.write(table(out, os.get_terminal_size(1).columns))
    sys.stdout.write(re.sub(r'\x1b\[[0-9;]*m', '', table(out, 100)))


if __name__ == '__main__':
    main()
