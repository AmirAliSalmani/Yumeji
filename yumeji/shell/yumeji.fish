# yumeji.fish   fish reads this in every new Ghostty window (see conf.d/yumeji.fish). It tells the window when it was opened (see clock.sh), so that all windows show the same moment of the valley
test "$YUMEJI" = off # a window without the valley (yumeji wide)
or set -g __yumeji_clock (sh ~/.local/lib/yumeji/shell/clock.sh $fish_pid 2>/dev/null)
if test -n "$__yumeji_clock"
    function __yumeji_tell --on-event fish_prompt # at every prompt: "reset" and some programs put all colours back
        printf %s "$__yumeji_clock"
        if test -s ~/.local/share/yumeji/news # there is a newer Yumeji: said once
            command cat ~/.local/share/yumeji/news
            command rm -f ~/.local/share/yumeji/news
        end
    end
end
if not command -q yumeji # some desktops only look into ~/.local/bin after the next login
    function yumeji
        ~/.local/lib/yumeji/yumeji $argv
    end
end
