#!/usr/bin/env bash
# Restore this rice on a fresh Arch install.
#   ./install.sh            install packages + link dotfiles
#   ./install.sh --link     only link dotfiles (no package installs)
set -euo pipefail

DOTFILES="$(cd "$(dirname "$0")" && pwd)"
PACKAGES=(zsh git hypr waybar wofi ghostty alacritty tmux lazygit htop xdg)
NVIM_REPO="${NVIM_REPO:-https://github.com/sierrast91/nvim-config.git}"
BACKUP="$HOME/.dotfiles-backup/$(date +%Y%m%d-%H%M%S)"

read_list() { [ -f "$1" ] && grep -vE '^\s*(#|$)' "$1" || true; }

install_packages() {
    echo ":: Installing repo packages"
    mapfile -t pkgs < <( { read_list "$DOTFILES/packages/base.txt"; read_list "$DOTFILES/packages/pacman.txt"; } | sort -u)
    sudo pacman -Syu --needed "${pkgs[@]}"

    mapfile -t aur < <(read_list "$DOTFILES/packages/aur.txt")
    if [ ${#aur[@]} -gt 0 ]; then
        if ! command -v yay >/dev/null; then
            echo ":: Installing yay"
            sudo pacman -S --needed base-devel git
            tmp=$(mktemp -d)
            git clone https://aur.archlinux.org/yay-bin.git "$tmp/yay-bin"
            (cd "$tmp/yay-bin" && makepkg -si --noconfirm)
        fi
        echo ":: Installing AUR packages"
        yay -S --needed "${aur[@]}"
    fi
}

# Move real files that would block a symlink into $BACKUP (never delete).
backup_conflicts() {
    local pkg=$1 rel
    while IFS= read -r -d '' f; do
        rel=${f#"$DOTFILES/$pkg/"}
        if [ -e "$HOME/$rel" ] && [ ! -L "$HOME/$rel" ]; then
            mkdir -p "$BACKUP/$(dirname "$rel")"
            mv "$HOME/$rel" "$BACKUP/$rel"
            echo "   backed up ~/$rel -> $BACKUP/$rel"
        fi
    done < <(find "$DOTFILES/$pkg" -type f -print0)
}

link_dotfiles() {
    command -v stow >/dev/null || sudo pacman -S --needed stow
    echo ":: Linking dotfiles"
    for pkg in "${PACKAGES[@]}"; do
        backup_conflicts "$pkg"
        # --no-folding: link individual files, never whole directories,
        # so app caches can't end up inside this repo.
        stow --no-folding --restow --dir "$DOTFILES" --target "$HOME" "$pkg"
        echo "   $pkg"
    done

    # Old zsh files that are now dead (ZDOTDIR points to ~/.config/zshell)
    for f in .zprofile .zshrc .zlogin; do
        if [ -e "$HOME/$f" ] && [ ! -L "$HOME/$f" ]; then
            mkdir -p "$BACKUP"
            mv "$HOME/$f" "$BACKUP/$f"
            echo "   moved unused ~/$f -> $BACKUP/$f"
        fi
    done

    if [ ! -e "$HOME/.config/nvim" ]; then
        echo ":: Cloning neovim config from $NVIM_REPO"
        git clone "$NVIM_REPO" "$HOME/.config/nvim"
    fi

    command -v xdg-user-dirs-update >/dev/null && xdg-user-dirs-update
    mkdir -p "$HOME/Pictures/wallpapers"

    if [ "$(basename "${SHELL:-}")" != zsh ] && command -v zsh >/dev/null; then
        echo ":: Setting zsh as login shell"
        chsh -s "$(command -v zsh)"
    fi
}

[ "${1:-}" = "--link" ] || install_packages
link_dotfiles
echo ":: Done. Log out and back in on TTY1 to start Hyprland."
