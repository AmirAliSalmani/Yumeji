# yumeji.bash   bash reads this in every new Ghostty window (see the end of ~/.bashrc). It tells the window when it was opened, so that all windows show the same moment of the valley, and wakes the keeper.
# The message lies in the two faintest bits of ten of the 256 colours. Nothing here starts a program that the shell would have to wait for
__yumeji() {
  local comm s up d start p=$PPID top=$$ i c v level=(0 95 135 175 215 255) sum=677 x y z m= py=/usr/bin/python3 news=~/.local/share/yumeji/news
  read -r comm < "/proc/$p/comm" || return      # only the first shell of a window knows when the window was opened. Ghostty starts it with the help of a little "sh"
  if [ "$comm" = sh ]; then read -r -a s < "/proc/$p/stat" && top=$p p=${s[3]} && read -r comm < "/proc/$p/comm" || return; fi
  [[ $comm == ghostty* || $comm == .ghostty* ]] && read -r -a s < "/proc/$top/stat" && read -r up _ < /proc/uptime || return
  start=$(( s[21] * 16 / 100 )); d=$(( 10#${up/./} * 16 / 100 - start )); (( d < 0 )) && d=0; (( d > 4095 )) && d=4095
  v=($(( start >> 30 & 63 )) $(( start >> 24 & 63 )) $(( start >> 18 & 63 )) $(( start >> 12 & 63 )) $(( start >> 6 & 63 )) $(( start & 63 )) $(( d >> 6 )) $(( d & 63 )))
  for i in 0 1 2 3 4 5 6 7; do (( sum += v[i] * (i * 5 + 3) )); done
  v+=($(( sum >> 6 & 63 )) $(( sum & 63 )))
  for i in 0 1 2 3 4 5 6 7 8 9; do
    c=$(( 184 + i ))
    printf -v x '%02x' $(( level[c / 36] & ~3 | v[i] & 3 )); printf -v y '%02x' $(( level[c / 6 % 6] & ~3 | v[i] >> 2 & 3 )); printf -v z '%02x' $(( level[c % 6] & ~3 | v[i] >> 4 & 3 ))
    m+=";$(( 200 + i ));rgb:$x/$y/$z"
  done
  printf -v __yumeji_clock '\e]4%s\e\\' "$m"
  __yumeji_tell() { printf %s "$__yumeji_clock"; }      # again at every prompt: "reset" and some programs put all colours back
  __yumeji_tell
  if (( BASH_VERSINFO[0] * 100 + BASH_VERSINFO[1] >= 501 )); then PROMPT_COMMAND+=(__yumeji_tell); else PROMPT_COMMAND="${PROMPT_COMMAND:+$PROMPT_COMMAND; }__yumeji_tell"; fi
  if [ -s "$news" ]; then printf '%s\n' "$(< "$news")"; rm -f "$news"; fi      # there is a newer Yumeji: said once
  [ -x "$py" ] || py=python3
  ( setsid "$py" -IS ~/.local/lib/yumeji/keeper.py "$p" "$$" < /dev/null > /dev/null 2>&1 & )
}
[ "$YUMEJI" = off ] || __yumeji      # off: a window without the valley (yumeji wide)
unset -f __yumeji
command -v yumeji > /dev/null || yumeji() { ~/.local/lib/yumeji/yumeji "$@"; }      # some desktops only look into ~/.local/bin after the next login
