# news.py   is there a newer Yumeji? Once a week the keeper lets this program ask GitHub for the latest release, and it leaves a line for your next window. "yumeji update" asks at once and fetches it.
# It sends nothing about you or your computer. "yumeji news off" ends the weekly look
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.request

PLACE = 'https://github.com/AmirAliSalmani/Yumeji'
ASK = 'https://api.github.com/repos/AmirAliSalmani/Yumeji/releases/latest'
NOTES, HERE = os.path.expanduser('~/.local/share/yumeji'), os.path.dirname(os.path.abspath(__file__))
HEART, KEY, SOFT, PLAIN = ('\x1b[35m♡\x1b[0m ', '\x1b[33m', '\x1b[90m', '\x1b[0m')


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'yumeji', 'Accept': '*/*'}), timeout=20)


def number(text):
    """v1.2 -> (1, 2, 0)"""
    return tuple([*(int(x) for x in re.findall(r'\d+', text)), 0, 0, 0][:3])


def mine():
    with open(HERE + '/VERSION') as f:
        return f.read().strip()


def latest():
    """the newest release: its tag, and the line that was written for it"""
    try:
        with get(ASK) as f:
            x = json.load(f)
        tag, line = x['tag_name'], x.get('name') or ''
    except urllib.error.HTTPError as e:      # too many questions from this address: then only the tag
        if e.code not in (403, 429):
            raise
        with get(PLACE + '/releases/latest') as f:
            tag, line = f.geturl().rsplit('/', 1)[1], ''
    if not re.fullmatch(r'v?\d+(\.\d+){0,2}', tag):
        raise ValueError('a release without a number')
    line = ''.join(c for c in line if c.isprintable())[:160]
    line = re.sub(rf'^\s*(yumeji\b)?\s*(v?{re.escape(tag.lstrip("v"))}(?![\d.]*\d))?\s*[:,–—-]*\s*', '', line, flags=re.I).strip()      # "Yumeji 1.1: spring has come" -> "spring has come"
    return tag, line


def title(tag, line):
    return f'Yumeji {tag.lstrip("v")} is here' + (f': {line}' if line else '')


def look():
    """the weekly look: a line for the next window, once for every new version"""
    os.makedirs(NOTES, exist_ok=True)
    try:
        with open(NOTES + '/news.json') as f:
            note = json.load(f)
    except (OSError, ValueError):
        note = {}
    tag, line = latest()
    if number(tag) > number(mine()) and note.get('told') != tag:
        with open(NOTES + '/news.new', 'w') as f:
            f.write(f'{HEART}{title(tag, line).rstrip(".")}. {SOFT}Type{PLAIN} {KEY}yumeji update{PLAIN} {SOFT}to get it.{PLAIN}\n')
        os.replace(NOTES + '/news.new', NOTES + '/news')
        note['told'] = tag
    note['looked'] = time.time()
    with open(NOTES + '/news.json', 'w') as f:
        json.dump(note, f)


def update():
    from setup import fold
    try:
        tag, line = latest()
    except (OSError, ValueError, KeyError) as e:
        sys.exit(fold(f'I cannot reach GitHub right now ({e}). Nothing has changed.'))
    if number(tag) <= number(mine()):
        return print(f'{HEART}You have the newest Yumeji ({mine()}).')
    print(fold(f'{HEART}{title(tag, line)}'))
    os.makedirs(NOTES, exist_ok=True)
    for old in os.listdir(NOTES):      # from a time when the net was cut off in the middle
        if old.startswith('new-'):
            shutil.rmtree(f'{NOTES}/{old}', ignore_errors=True)
    new = tempfile.mkdtemp(prefix='new-', dir=NOTES)
    try:
        with get(f'{PLACE}/archive/refs/tags/{tag}.tar.gz') as f, open(new + '/yumeji.tar.gz', 'wb') as to:
            n = 0
            while True:
                x = f.read(1 << 16)
                if not x:
                    break
                to.write(x)
                n += len(x)
                if sys.stdout.isatty():
                    print(f'\r  fetching it … {n / 1e6:.1f} MB', end='', flush=True)
        if sys.stdout.isatty():
            print()
        with tarfile.open(new + '/yumeji.tar.gz') as t:
            t.extractall(new, **({'filter': 'data'} if hasattr(tarfile, 'data_filter') else {}))
        setup = next(f'{new}/{x}/yumeji/setup.py' for x in os.listdir(new) if os.path.isfile(f'{new}/{x}/yumeji/setup.py'))
        return sys.exit(subprocess.run([sys.executable, '-IS', setup, 'install', '--version', tag.lstrip('v')]).returncode)
    except (OSError, EOFError, StopIteration, tarfile.TarError) as e:
        sys.exit(fold(f'\nThat did not work ({e}). The version you have stays as it is.'))
    finally:
        shutil.rmtree(new, ignore_errors=True)


if __name__ == '__main__':
    look()
