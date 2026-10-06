# dotfiles

Arch Linux + Hyprland (Lua config, Hyprland ≥ 0.56). Keybinds and layout follow
[Omarchy](https://github.com/basecamp/omarchy)'s defaults without depending on it; colors are
Catppuccin Mocha everywhere.

| Package     | What                                   |
|-------------|----------------------------------------|
| `hypr`      | `hyprland.lua`, `hyprpaper.conf`       |
| `waybar`    | bar config, modules, Catppuccin style  |
| `wofi`      | launcher style                         |
| `alacritty` | terminal + vendored Catppuccin theme   |
| `zsh`       | `.zshenv`, `.zprofile`, zinit + p10k   |
| `tmux`, `lazygit`, `htop`, `git`, `xdg` | the rest  |

Neovim lives in its own repo (`sierrast91/nvim-config`) and is cloned by `install.sh`.

## How it's laid out (and why the old setup ate Electron caches)

Each top-level folder is a [GNU Stow](https://www.gnu.org/software/stow/) *package* that mirrors
`$HOME`. `install.sh` runs `stow --no-folding`, which symlinks **individual files** —
`~/.config` and `~/.config/hypr` stay real directories. Stowing one big `.config` folder makes
`~/.config` itself a symlink into the repo, so every app's cache lands in git.

To add a new app:

```sh
mkdir -p ~/dotfiles/foo/.config/foo
mv ~/.config/foo/foo.conf ~/dotfiles/foo/.config/foo/
# add "foo" to PACKAGES in install.sh, then
./install.sh --link
```

Only move config files you actually wrote, never cache/state dirs.

## Keybinds (SUPER = Windows key)

| Keys | Action |
|---|---|
| `SUPER + Return` / `+ ALT + Return` | terminal / terminal in tmux |
| `SUPER + Space` | app launcher (wofi) |
| `SUPER + SHIFT + Return` or `+ SHIFT + B` | browser |
| `SUPER + SHIFT + N` / `+ SHIFT + D` | nvim / lazygit |
| `SUPER + W` or `Q` | close window |
| `SUPER + T` / `F` / `ALT + F` | float / fullscreen / maximize |
| `SUPER + J` / `P` | toggle split / pseudo |
| `SUPER + arrows` / `+ SHIFT + arrows` | focus / swap |
| `SUPER + -` / `=` (`+ SHIFT` for height) | resize |
| `SUPER + 1..0` / `+ SHIFT` / `+ SHIFT + ALT` | workspace / move window / move silently |
| `SUPER + Tab` / `SHIFT + Tab` / `CTRL + Tab` | next / prev / last workspace |
| `SUPER + S` / `ALT + S` | scratchpad / send to scratchpad |
| `SUPER + G` | group (tabs) |
| `ALT + Tab` | cycle windows |
| `Print` | region screenshot → clipboard |
| `SUPER + ,` / `SHIFT + ,` | dismiss notification / all |
| `SUPER + Escape` | log out |

## Fresh install / reinstall

### Before wiping (on the old system)

1. **Push your Neovim config.** The commit this repo pointed at (`2a7c6c8`) is not on GitHub.
   `cd ~/.config/nvim && git push`
2. **Save the package list:** `./scripts/save-packages.sh`, then commit + push.
3. **Back up what's not in git** to an external drive (or keep `/home` – see below):
   - `~/.ssh`, `~/.gnupg`
   - `~/Pictures` (wallpapers go in `~/Pictures/wallpapers`), `~/Documents`, …
   - `~/.mozilla` (Firefox profile) if you don't use Firefox Sync
   - `~/st`, `~/STM32CubeMX` (STM32 tools – or just reinstall them)
   - Ollama models are re-downloadable; skip them unless your connection is slow.

### After installing Arch

```sh
sudo pacman -S --needed git
git clone https://github.com/sierrast91/dotfiles ~/dotfiles
cd ~/dotfiles
./install.sh           # packages from packages/*.txt (+ yay for AUR) and symlinks
# ./install.sh --link  # only symlinks
```

Existing files that would be replaced are moved to `~/.dotfiles-backup/<timestamp>/`, never
deleted. Log in on TTY1 and Hyprland starts (`.zprofile`).

## Partitioning

20 GB root is too small once pacman cache, Ollama and CUDA are in it. Suggested layouts:

- **Recommended: one btrfs partition with `@` and `@home` subvolumes** (archinstall's default
  btrfs layout). Root and home share all free space, so there is no split to get wrong, and with
  `snapper` + `snap-pac` every `pacman -Syu` takes a snapshot you can roll back to from the boot
  menu (`grub-btrfs` or `limine-snapper-sync`). Omarchy uses this setup.
- **ext4, separate partitions:** root **100 GB** is plenty if Ollama models are kept on `/home`
  (below); otherwise go 200–250 GB. The upside: you can reinstall root later without touching
  `/home`.

Either way, keep `/boot` (EFI) at 1 GB.

You don't need to reinstall just to grow root: from a live USB, GParted can shrink `/home` and
grow `/` (slow if it has to move data – back up first).

### Ollama models off the root partition

`ollama.service` keeps everything in `/var/lib/ollama`. Easiest robust move is a bind mount, so
the service doesn't need any changes:

```sh
sudo systemctl stop ollama
sudo mkdir -p /home/ollama
sudo cp -a /var/lib/ollama/. /home/ollama/       # check it worked, then empty the old dir
echo '/home/ollama  /var/lib/ollama  none  bind  0 0' | sudo tee -a /etc/fstab
sudo systemctl daemon-reload && sudo mount /var/lib/ollama
sudo systemctl start ollama
```

On a btrfs `@`/`@home` layout this isn't needed (same pool), but it keeps models out of root
snapshots.
