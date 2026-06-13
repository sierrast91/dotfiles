EDITOR="nvim"
VISUAL="$EDITOR"

#wayland requirements
export LIBVA_DRIVER_NAME=nvidia
export GMB_BACKEND=nvidia-drm
export __GLX_VENDOR_LIBRARY_NAME=nvidia
export WLR_NO_HARDWARE_CURSORS=1

export XDG_SESSION_TYPE=wayland

export XDG_CONFIG_HOME="$HOME/.config"
export XDG_CACHE_HOME="$HOME/.cache"
export XDG_DATA_HOME="$HOME/.local/share"

export ZDOTDIR="$HOME/.config/zshell"

hyprland
