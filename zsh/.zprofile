# Login shell. Env vars live in ~/.zshenv; NVIDIA/Wayland vars live in
# ~/.config/hypr/hyprland.conf so they only apply to the Hyprland session.

# Start Hyprland only on TTY1 and only if no graphical session is running,
# so TTY2+, SSH and nested login shells still give you a normal prompt.
if [ -z "$WAYLAND_DISPLAY" ] && [ "$XDG_VTNR" = 1 ]; then
    if command -v start-hyprland >/dev/null 2>&1; then
        exec start-hyprland
    else
        exec Hyprland
    fi
fi
