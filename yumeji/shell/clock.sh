#!/bin/sh
# clock.sh SHELL_PID   for zsh and fish: prints the message that tells a new window when it was opened, and wakes the keeper. The same as yumeji.bash, but for any sh. It needs two thousandths of a second
stat() { read -r line < "/proc/$1/stat" && set -- ${line##*) } && up=$2 start=${20}; }
name() { read -r comm < "/proc/$1/comm"; }
stat "$1" && p=$up && name "$p" || exit 1
if [ "$comm" = sh ]; then stat "$p" && p=$up && name "$p" || exit 1; fi      # Ghostty starts the shell with the help of a little "sh"
case $comm in ghostty* | .ghostty*) ;; *) exit 1 ;; esac
read -r now _ < /proc/uptime; now=${now%.*}${now#*.}; start=$((start * 16 / 100)); d=$((now * 16 / 100 - start)); [ $d -ge 0 ] || d=0; [ $d -le 4095 ] || d=4095
shell=$1; set -- $((start >> 30 & 63)) $((start >> 24 & 63)) $((start >> 18 & 63)) $((start >> 12 & 63)) $((start >> 6 & 63)) $((start & 63)) $((d >> 6)) $((d & 63))
sum=677 i=0; for v in "$@"; do sum=$((sum + v * (i * 5 + 3))) i=$((i + 1)); done; set -- "$@" $((sum >> 6 & 63)) $((sum & 63))
level() { l=$(($1 > 0 ? 55 + 40 * $1 : 0)); }
i=0; printf '\033]4'
for v in "$@"; do
  c=$((184 + i)); level $((c / 36)); x=$((l & ~3 | v & 3)); level $((c / 6 % 6)); y=$((l & ~3 | v >> 2 & 3)); level $((c % 6)); z=$((l & ~3 | v >> 4 & 3))
  printf ';%d;rgb:%02x/%02x/%02x' $((200 + i)) $x $y $z; i=$((i + 1))
done
printf '\033\\'
py=/usr/bin/python3; [ -x "$py" ] || py=python3
( setsid "$py" -IS "${0%/*}/../keeper.py" "$p" "$shell" < /dev/null > /dev/null 2>&1 & )
