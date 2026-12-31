# Yumeji

**A living pixel art valley behind the words in your terminal.** There is a lake, a watermill, and two people who live in it with their cat. They have their own days, seasons and weather.

![A terminal window with a snowy lake at night behind its text. Somebody types "yumeji fireworks", golden fireworks open over the far shore, a woman comes running to the man at the lake, and they watch together.](docs/pictures/film.webp)

### [Watch the valley in your browser](https://amiralisalmani.github.io/Yumeji/)

| Spring: `yumeji braid` | Summer: `yumeji lantern` |
| --- | --- |
| ![He has braided her hair, under a cherry tree in bloom.](docs/pictures/spring.webp) | ![They drink tea on a blanket at night. A lantern hangs on the low branch.](docs/pictures/summer.webp) |
| **Autumn: `yumeji coat`** | **Winter: `yumeji snowman`** |
| ![He puts his coat around her shoulders. Red and orange leaves fall.](docs/pictures/autumn.webp) | ![They have built a snowman, and it wears his scarf.](docs/pictures/winter.webp) |

The name is Japanese. 夢路, *yumeji* (yoo-MEH-jee), is the path you walk on in your dreams.

## Put it in your terminal

```bash
curl -fsSL https://raw.githubusercontent.com/AmirAliSalmani/Yumeji/main/install.sh | bash
```

Then close all Ghostty windows once and open a new one. `yumeji undo` takes everything out again and brings back the terminal you had.

You need Linux, Python 3.9 or newer (most systems have it), and the terminal [Ghostty](https://ghostty.org) in version 1.3 or newer. Ghostty is free and very fast. This is how you get it:

| Your system | Ghostty |
| --- | --- |
| Ubuntu 26.04 | `sudo apt install ghostty` |
| Older Ubuntu, Mint, Debian | the package from [mkasberg/ghostty-ubuntu](https://github.com/mkasberg/ghostty-ubuntu) |
| Arch | `sudo pacman -S ghostty` |
| Fedora | `sudo dnf copr enable scottames/ghostty`, then `sudo dnf install ghostty` |
| openSUSE | `sudo zypper install ghostty` |
| Any other Linux | the ready-made file from [ghostty-appimage](https://github.com/pkgforge-dev/ghostty-appimage/releases), saved as `~/.local/bin/ghostty` and made executable |
| Mac, Windows | Yumeji does not run there yet, but [the browser](https://amiralisalmani.github.io/Yumeji/) shows you the valley |

## What you can call

Rowan and Wren come and go on their own. If you want to see something now, type `yumeji` and one of these words. `yumeji` alone shows them all.

| | |
| --- | --- |
| The two | `home` `back` `lantern` `hug` `lean` `nest` `nap` `read` `picnic` `cat` `coat` `braid` `stones` `snowman` `join` `part` |
| Wren alone | `sketch` `clouds` `leaf` |
| Passing by | `train` `cranes` `birds` `flock` `fireworks` `rainbow` |
| Weather | `rain` `snow` `sakura` `fireflies`: the same word again, and it stops |
| Light | `night` for light letters, `day` for dark letters, `calm` for only your words |
| Extras | `neko` the cat, `sparkle` stars at your cursor, `focus` a fainter picture |
| Time | `clock`: a day in the valley lasts four hours, or follows your own clock<br>`quiet`: nobody comes by themselves until you call the next scene |
| Window | `wide`: one window without the valley, with all its width for your words |

## It leaves your work alone

- Nothing in the valley reacts to what you type or run.
- Your words stay sharp. Copying, tabs, splits, zoom and full screen work as before.
- The words have the upper left of the window. The people have their place below and on the right, so your lines do not run over them.
- It takes about 4% of the graphics chip while you read and 7 to 10% while you type (measured on a laptop with Intel Iris Xe graphics and a 1920x1080 screen).

## New versions

`yumeji update` gets the newest version and keeps your choices. If something goes wrong, the version you have stays in place.

Once a week Yumeji asks GitHub whether there is a newer version. If there is one, it tells you once when you open a terminal. It never updates by itself, and it sends nothing about you. `yumeji news off` stops the weekly look.

## What it puts on your computer

Everything stays in your home folder, and it needs no password:

- the program in `~/.local/lib/yumeji`, the command `~/.local/bin/yumeji`, and your choices in `~/.config/yumeji.json`
- `~/.config/ghostty/yumeji.conf`, and a marked block at the end of your Ghostty settings that loads it
- a marked block at the end of `~/.bashrc` or `~/.zshrc`, or one file for fish
- copies of these files as they were before, in `~/.local/share/yumeji`

There is also a small helper for Ghostty, [gentle.c](yumeji/gentle.c). It lets the graphics chip rest between two pictures and gives later windows their full size. The installer builds it if you have a C compiler such as gcc, and the desktop loads it when you open Ghostty from the menu. If you start Ghostty in another way, put `LD_PRELOAD=$HOME/.local/lib/yumeji/gentle.so` in front of it. Without the helper everything works too, but the valley needs about twice as much while you read. `--no-helper` leaves it out:

```bash
curl -fsSL https://raw.githubusercontent.com/AmirAliSalmani/Yumeji/main/install.sh | bash -s -- --no-helper
```

## Still young

This is the first version. It was tested by hand on one laptop with Intel graphics, Ubuntu 26.04 and GNOME, with Ghostty 1.3 and 1.4 and bash. [An automatic test](.github/workflows/try.yml) installs, uses, updates and removes it on six Linux systems with bash, zsh and fish, but it cannot see the picture. If something looks wrong on your computer, please [open an issue](https://github.com/AmirAliSalmani/Yumeji/issues) and say which graphics chip you have.

## Who made it

Yumeji is an idea by [AmirAli Salmani](https://github.com/AmirAliSalmani), who said what it should be and what had to go. Claude, an AI by Anthropic, wrote the code and drew the pictures.

The licence is [MIT](LICENSE), so you can use, change and share it. If you build something on it, please mention AmirAli Salmani and link here. Stories, fan art and videos are welcome. Please mention Yumeji and link back here.
