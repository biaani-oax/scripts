#!/usr/bin/env python3
"""
check_inkscape.py - check that this computer can run the inkscape/ scripts
(navidad/esferas: encaje_nombres.py, encaje_tableros.py).

It checks:
  1. Python 3.9+ with numpy and Pillow (pip install -r requirements.txt)
  2. Inkscape is installed AND callable from the command line ("inkscape --version")
  3. Inkscape is 1.2 or newer (1.4 recommended)
  4. The "Hello Autumn" font is installed for this user / system

If something is missing it prints how to fix it on this OS (Windows, macOS, Linux).
Exit code 0 = ready, 1 = something to fix.

    python inkscape/check_inkscape.py        (from the repo root; python3 on macOS/Linux)
"""
import os
import platform
import re
import shutil
import subprocess
import sys

FONT = 'Hello Autumn'
MIN_VERSION = (1, 2)
SYSTEM = platform.system()          # 'Windows', 'Darwin', 'Linux'

KNOWN_PATHS = {
    'Windows': [r'C:\Program Files\Inkscape\bin\inkscape.exe',
                r'C:\Program Files (x86)\Inkscape\bin\inkscape.exe'],
    'Darwin': ['/Applications/Inkscape.app/Contents/MacOS/inkscape',
               os.path.expanduser('~/Applications/Inkscape.app/Contents/MacOS/inkscape')],
    'Linux': ['/usr/bin/inkscape', '/usr/local/bin/inkscape', '/snap/bin/inkscape'],
}

problems = []


def ok(msg):
    print(f'  [OK]   {msg}')


def bad(msg, fix):
    print(f'  [FAIL] {msg}')
    for line in fix.strip('\n').splitlines():
        print(f'         {line}')
    problems.append(msg)


def warn(msg):
    print(f'  [WARN] {msg}')


# ------------------------------------------------------------------ install / PATH help
def install_help():
    if SYSTEM == 'Windows':
        return '''Install Inkscape 1.4 (pick one):
  winget install --id Inkscape.Inkscape -e
  or download the installer from https://inkscape.org/release/
Then put it on PATH (see below) and open a NEW terminal.'''
    if SYSTEM == 'Darwin':
        return '''Install Inkscape 1.4 (pick one):
  brew install --cask inkscape
  or download the .dmg from https://inkscape.org/release/ and drag it to Applications
Then put it on PATH (see below) and open a NEW terminal.'''
    return '''Install Inkscape 1.4 from the official PPA (Ubuntu/Debian-based):
  sudo apt remove inkscape            # only if an old 1.2.x is installed
  sudo add-apt-repository ppa:inkscape.dev/stable
  sudo apt update && sudo apt install inkscape
Avoid the snap/flatpak builds: they cannot read this script's temporary files.'''


def path_help(exe):
    folder = os.path.dirname(exe)
    if SYSTEM == 'Windows':
        return f'''Add "{folder}" to your user PATH. In PowerShell:
  [Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path", "User") + ";{folder}", "User")
then open a NEW terminal and run: inkscape --version'''
    if SYSTEM == 'Darwin':
        return f'''Add it to PATH for zsh (the macOS default shell):
  echo 'export PATH="{folder}:$PATH"' >> ~/.zprofile
  source ~/.zprofile
then run: inkscape --version'''
    return f'''Add it to PATH:
  echo 'export PATH="{folder}:$PATH"' >> ~/.profile
then log out and back in (or: source ~/.profile) and run: inkscape --version'''


# ------------------------------------------------------------------ checks
def check_python():
    print('Python')
    if sys.version_info < (3, 9):
        bad(f'Python {platform.python_version()} is too old', 'Install Python 3.9 or newer.')
    else:
        ok(f'Python {platform.python_version()} ({sys.executable})')
    for mod, pkg in (('numpy', 'numpy'), ('PIL', 'Pillow')):
        try:
            m = __import__(mod)
            ok(f'{pkg} {getattr(m, "__version__", "")}')
        except ImportError:
            bad(f'{pkg} is not installed for this Python',
                f'{os.path.basename(sys.executable)} -m pip install -r requirements.txt')


def inkscape_version(exe):
    try:
        r = subprocess.run([exe, '--version'], capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, str(e)
    out = (r.stdout or '') + (r.stderr or '')
    m = re.search(r'Inkscape\s+(\d+)\.(\d+)(?:\.(\d+))?', out)
    if r.returncode != 0 or not m:
        return None, out.strip()[:200]
    return tuple(int(x or 0) for x in m.groups()), m.group(0)


def check_inkscape():
    print('Inkscape')
    on_path = shutil.which('inkscape')
    env = os.environ.get('INKSCAPE')
    if on_path:
        ver, txt = inkscape_version('inkscape')
        if ver is None:
            bad(f'"inkscape" is on PATH ({on_path}) but "inkscape --version" failed: {txt}',
                install_help())
            return
        ok(f'"inkscape --version" works: {txt} ({on_path})')
        if ver[:2] < MIN_VERSION:
            bad(f'Inkscape {".".join(map(str, ver))} is too old (need 1.2+, 1.4 recommended)',
                install_help())
        real = os.path.realpath(on_path)
        if SYSTEM == 'Linux' and ('/snap/' in real or on_path.startswith('/snap/')):
            warn('This is the snap build: it cannot see files in /tmp, so the union and '
                 'the PNG renders may fail. Prefer the PPA build (see below).')
            print('\n'.join('         ' + l for l in install_help().splitlines()))
        return

    if env and os.path.isfile(env):
        ver, txt = inkscape_version(env)
        if ver:
            ok(f'INKSCAPE={env} works: {txt} (the scripts will use it)')
            warn('"inkscape" itself is not on PATH; that is fine for these scripts.')
            return

    found = [p for p in KNOWN_PATHS.get(SYSTEM, []) if os.path.isfile(p)]
    if found:
        ver, txt = inkscape_version(found[0])
        msg = f'Inkscape is installed ({txt or found[0]}) but "inkscape" is NOT on PATH'
        bad(msg, path_help(found[0]))
        print('         (The scripts still find it there, but the command line will not.)')
        return
    if SYSTEM == 'Linux' and shutil.which('flatpak'):
        r = subprocess.run(['flatpak', 'info', 'org.inkscape.Inkscape'], capture_output=True)
        if r.returncode == 0:
            bad('Only the flatpak Inkscape is installed; it is not a plain "inkscape" command '
                'and is sandboxed', install_help())
            return
    bad('Inkscape was not found', install_help())


def font_dirs():
    h = os.path.expanduser('~')
    if SYSTEM == 'Windows':
        return [os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts'),
                os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Microsoft', 'Windows', 'Fonts')]
    if SYSTEM == 'Darwin':
        return [os.path.join(h, 'Library', 'Fonts'), '/Library/Fonts']
    return [os.path.join(h, '.local', 'share', 'fonts'), os.path.join(h, '.fonts'),
            '/usr/share/fonts', '/usr/local/share/fonts']


def check_font():
    print('Font')
    key = FONT.lower().replace(' ', '')
    if shutil.which('fc-list'):          # Linux (and macOS with fontconfig)
        r = subprocess.run(['fc-list', ':', 'family'], capture_output=True, text=True)
        if any(key == f.strip().lower().replace(' ', '') for line in r.stdout.splitlines()
               for f in line.split(',')):
            ok(f'"{FONT}" is installed (fc-list)')
            return
    for d in font_dirs():
        for root, _, files in os.walk(d):
            for f in files:
                n = f.lower().replace(' ', '').replace('-', '').replace('_', '')
                if n.startswith(key) and n.endswith(('.otf', '.ttf')) and 'honey' not in n:
                    ok(f'"{FONT}" is installed ({os.path.join(root, f)})')
                    return
    here = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
    if SYSTEM == 'Windows':
        how = 'Right-click "Hello Autumn.otf" > Install (or "Install for all users").'
    elif SYSTEM == 'Darwin':
        how = 'Double-click "Hello Autumn.otf" > Install Font (Font Book).'
    else:
        how = 'mkdir -p ~/.local/share/fonts && cp "Hello Autumn.otf" ~/.local/share/fonts/ && fc-cache -f'
    bad(f'Font "{FONT}" is not installed (Inkscape draws the names with it)',
        f'''It is a paid font (Graphix Line Studio), so it is not in git.
Copy "Hello Autumn.otf" (only the .otf, not the .ttf too) into
  {here}
and install it: {how}
Restart Inkscape afterwards.''')


def main():
    print(f'encaje-nombres check on {SYSTEM} {platform.release()} ({platform.machine()})\n')
    check_python()
    print()
    check_inkscape()
    print()
    check_font()
    print()
    if problems:
        print(f'{len(problems)} thing(s) to fix, see [FAIL] above.')
        return 1
    print('All good: you can run inkscape/navidad/esferas/encaje_nombres.py')
    return 0


if __name__ == '__main__':
    sys.exit(main())
