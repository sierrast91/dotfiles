# ~/.zshenv — the ONLY zsh file that has to live in $HOME.
# zsh reads it first for every shell; all it does is point zsh at
# ~/.config/zshell, where .zshrc holds everything else.
# Don't add more here: put settings in ~/.config/zshell/.zshrc.

export XDG_CONFIG_HOME="$HOME/.config"
export XDG_CACHE_HOME="$HOME/.cache"
export XDG_DATA_HOME="$HOME/.local/share"
export XDG_STATE_HOME="$HOME/.local/state"

export ZDOTDIR="$XDG_CONFIG_HOME/zshell"
