# Read by every zsh (login, interactive, scripts) before anything else.
# Keep this small: env vars only.

export XDG_CONFIG_HOME="$HOME/.config"
export XDG_CACHE_HOME="$HOME/.cache"
export XDG_DATA_HOME="$HOME/.local/share"
export XDG_STATE_HOME="$HOME/.local/state"

# zsh looks for .zprofile/.zshrc here (must be set in ~/.zshenv to take effect)
export ZDOTDIR="$XDG_CONFIG_HOME/zshell"

export EDITOR="nvim"
export VISUAL="$EDITOR"

