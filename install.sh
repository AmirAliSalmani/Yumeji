#!/bin/sh
# Yumeji: a living pixel art valley behind your Ghostty terminal.      https://github.com/AmirAliSalmani/Yumeji
#
#   curl -fsSL https://raw.githubusercontent.com/AmirAliSalmani/Yumeji/main/install.sh | bash
#
# It looks whether this computer has what Yumeji needs, fetches the latest release from GitHub and hands over to yumeji/setup.py, which puts it into your home folder and says what it has changed.
# No password is needed, and "yumeji undo" takes everything out again. Started from a copy of the repository, it installs that copy. Two options:
#   --no-helper      leave out the small helper for Ghostty (yumeji/gentle.c)
#   --version 1.0    take this release instead of the latest one
set -eu
PLACE=https://github.com/AmirAliSalmani/Yumeji
LOOK=https://amiralisalmani.github.io/Yumeji/

stop() {
  printf '%s\n' "$@" >&2
  exit 1
}

ghostty_here() {      # how this Linux gets Ghostty (from https://ghostty.org/docs/install/binary)
  ID='' ID_LIKE='' VERSION_ID=''
  if [ -r /etc/os-release ]; then . /etc/os-release; fi
  case " $ID $ID_LIKE " in
    *' ubuntu '* | *' debian '*) if [ "$ID" = ubuntu ] && [ "${VERSION_ID%%.*}" -ge 26 ]; then echo 'sudo apt install ghostty'; else echo 'the package from https://github.com/mkasberg/ghostty-ubuntu'; fi ;;
    *' arch '*) echo 'sudo pacman -S ghostty' ;;
    *' fedora '*) echo 'sudo dnf copr enable scottames/ghostty && sudo dnf install ghostty' ;;
    *suse*) echo 'sudo zypper install ghostty' ;;
    *' void '*) echo 'sudo xbps-install ghostty' ;;
    *' gentoo '*) echo 'sudo emerge -av ghostty' ;;
    *' solus '*) echo 'sudo eopkg install ghostty' ;;
    *' nixos '*) echo 'the package "ghostty" in your configuration' ;;
    *) echo 'the ready-made file from https://github.com/pkgforge-dev/ghostty-appimage/releases, saved as ~/.local/bin/ghostty and made executable' ;;
  esac
}

welcome() {      # the last words, when somebody comes for the first time
  printf '%s\n' '' "Welcome to the valley. You don't have to type anything: every ten minutes" 'or so somebody comes along, and the wind, the hours and the seasons take' "care of the rest. The words are only for the moments when you can't wait."
}

main() {
  version='' options=''
  while [ $# -gt 0 ]; do
    case $1 in
      --no-helper) options=--no-helper ;;
      --version) version=${2:?"which version?"}; shift ;;
      *) stop "I do not know $1. There are --no-helper and --version 1.0." ;;
    esac
    shift
  done
  [ "$(uname -s)" = Linux ] || stop "Yumeji only runs on Linux so far." "You can look at the valley in your browser: $LOOK"
  [ "$(id -u)" != 0 ] || stop "Please start this as yourself, not as root: Yumeji lives in your home folder."
  command -v ghostty > /dev/null || stop "Yumeji lives in the terminal Ghostty, and I cannot find it here." "" "  Get it with:   $(ghostty_here)" "  All ways:      https://ghostty.org/download" "" "Then run this again. If you only want to look: $LOOK"
  v=$(ghostty +version 2> /dev/null | sed -n '1s/^Ghostty \([0-9]*\)\.\([0-9]*\).*/\1 \2/p')
  if [ -n "$v" ] && [ "$((${v% *} * 100 + ${v#* }))" -lt 103 ]; then stop "Your Ghostty is version ${v% *}.${v#* }, and Yumeji needs 1.3 or newer." "Ways to a newer one: https://ghostty.org/download" "If you only want to look: $LOOK"; fi
  py=/usr/bin/python3; [ -x "$py" ] || py=$(command -v python3) || stop "Yumeji needs Python 3. Your package manager has it under the name python3."
  "$py" -IS -c 'import sys; sys.exit(sys.version_info < (3, 9))' || stop "Yumeji needs Python 3.9 or newer."

  if [ -e "$HOME/.local/lib/yumeji" ]; then first=''; else first=1; fi
  here=${0%install.sh}      # "curl ... | bash" has no file name
  if [ "$here" != "$0" ] && [ -f "${here:-./}yumeji/setup.py" ] && [ -z "$version" ]; then
    "$py" -IS "${here:-./}yumeji/setup.py" install $options
    if [ "$first" ]; then welcome; fi
    exit 0
  fi
  command -v curl > /dev/null || stop "I need curl to fetch Yumeji. Your package manager has it."
  tag=v${version#v}
  if [ -z "$version" ]; then tag=$(curl -fsSLI -o /dev/null -w '%{url_effective}' "$PLACE/releases/latest") || stop "I cannot reach GitHub right now. Please try again later."; tag=${tag##*/}; fi
  tmp=$(mktemp -d); trap 'rm -rf "${tmp:?}"' EXIT; trap 'exit 1' INT TERM
  : > "$tmp/yumeji.tar.gz"
  curl -fsSL "$PLACE/archive/refs/tags/$tag.tar.gz" -o "$tmp/yumeji.tar.gz" & fetch=$!
  while :; do      # how much has arrived already
    n=$(($(wc -c < "$tmp/yumeji.tar.gz") / 100000))
    if [ -t 1 ]; then printf '\rFetching Yumeji %s … %s MB' "${tag#v}" "$((n / 10)).$((n % 10))"; fi
    kill -0 "$fetch" 2> /dev/null || break
    sleep .2
  done
  echo
  wait "$fetch" || stop "That did not work. Nothing has changed on your computer."
  mkdir "$tmp/in"; tar -xzf "$tmp/yumeji.tar.gz" -C "$tmp/in" --strip-components=1 || stop "The file did not arrive in one piece. Please try again."
  "$py" -IS "$tmp/in/yumeji/setup.py" install --version "${tag#v}" $options
  if [ "$first" ]; then welcome; fi
}

main "$@"      # at the very end: if the net is cut off in the middle, nothing happens
