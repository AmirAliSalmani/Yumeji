# yumeji.zsh   zsh reads this in every new Ghostty window (see the end of .zshrc). It tells the window when it was opened (see clock.sh), so that all windows show the same moment of the valley
[[ $YUMEJI == off ]] || __yumeji_clock=$(sh ~/.local/lib/yumeji/shell/clock.sh $$ 2> /dev/null)      # off: a window without the valley (yumeji wide)
if [[ -n $__yumeji_clock ]]; then
  __yumeji_tell() {      # at every prompt: "reset" and some programs put all colours back
    print -rn -- "$__yumeji_clock"
    if [[ -s ~/.local/share/yumeji/news ]]; then command cat ~/.local/share/yumeji/news; command rm -f ~/.local/share/yumeji/news; fi      # there is a newer Yumeji: said once
  }
  precmd_functions+=(__yumeji_tell)
fi
(( $+commands[yumeji] )) || yumeji() { ~/.local/lib/yumeji/yumeji "$@" }      # some desktops only look into ~/.local/bin after the next login
