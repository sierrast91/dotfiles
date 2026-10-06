-- Hyprland config (Lua, Hyprland >= 0.56).
-- Based on the upstream example: https://github.com/hyprwm/Hyprland/blob/main/example/hyprland.lua
-- Wiki: https://wiki.hypr.land/configuring/
--
-- Layout and keybindings follow Omarchy's defaults (https://github.com/basecamp/omarchy,
-- default/hypr/*.lua) without depending on Omarchy itself. Colors are Catppuccin Mocha
-- to match alacritty/waybar/wofi.

------------------
---- MONITORS ----
------------------

hl.monitor({
    output   = "",
    mode     = "preferred",
    position = "auto",
    scale    = "auto",
})


---------------------
---- MY PROGRAMS ----
---------------------

local terminal = "alacritty"
local browser  = "firefox"
local menu     = "wofi --show drun"


-------------------
---- AUTOSTART ----
-------------------

hl.on("hyprland.start", function()
    -- Slow app launch fix (from Omarchy): hand the session env to systemd/dbus
    hl.exec_cmd("systemctl --user import-environment $(env | cut -d'=' -f 1)")
    hl.exec_cmd("dbus-update-activation-environment --systemd --all")

    hl.exec_cmd("waybar")
    hl.exec_cmd("mako")
    hl.exec_cmd("hyprpaper")
end)


-------------------------------
---- ENVIRONMENT VARIABLES ----
-------------------------------

hl.env("XCURSOR_SIZE", "24")
hl.env("HYPRCURSOR_SIZE", "24")

-- NVIDIA driving the display (desktop GPU), same as Omarchy's nvidia.lua for
-- GSP cards (RTX 20xx+). For GTX 10xx and older use NVD_BACKEND=egl instead.
-- GBM_BACKEND is intentionally not set anymore (breaks Firefox on current drivers).
-- Remove this block entirely on a laptop where the iGPU drives the screen.
hl.env("NVD_BACKEND", "direct")
hl.env("LIBVA_DRIVER_NAME", "nvidia")
hl.env("__GLX_VENDOR_LIBRARY_NAME", "nvidia")


-----------------------
---- LOOK AND FEEL ----
-----------------------

hl.config({
    general = {
        gaps_in  = 5,
        gaps_out = 10,

        border_size = 2,

        col = {
            active_border   = { colors = {"rgba(cba6f7ee)", "rgba(89b4faee)"}, angle = 45 }, -- mauve -> blue
            inactive_border = "rgba(45475aaa)",                                              -- surface1
        },

        resize_on_border = false,
        allow_tearing    = false,

        layout = "dwindle",
    },

    decoration = {
        rounding = 0,

        shadow = {
            enabled = false,
        },

        blur = {
            enabled  = true,
            size     = 3,
            passes   = 1,
            vibrancy = 0.1696,
        },
    },

    animations = {
        enabled = true,
    },

    dwindle = {
        preserve_split = true,
        force_split    = 2,
    },

    master = {
        new_status = "master",
    },

    misc = {
        force_default_wallpaper    = 0, -- hyprpaper sets the wallpaper
        disable_hyprland_logo      = true,
        disable_splash_rendering   = true,
        focus_on_activate          = true,
        on_focus_under_fullscreen  = 1,
        initial_workspace_tracking = 0,
    },

    cursor = {
        hide_on_key_press        = true,
        warp_on_change_workspace = 1,
    },

    binds = {
        hide_special_on_workspace_change = true,
    },
})

hl.curve("easeOutQuint", { type = "bezier", points = { {0.23, 1},  {0.32, 1} } })
hl.curve("linear",       { type = "bezier", points = { {0, 0},     {1, 1}    } })
hl.curve("almostLinear", { type = "bezier", points = { {0.5, 0.5}, {0.75, 1} } })
hl.curve("quick",        { type = "bezier", points = { {0.15, 0},  {0.1, 1}  } })

hl.animation({ leaf = "global",        enabled = true, speed = 10,   bezier = "default" })
hl.animation({ leaf = "border",        enabled = true, speed = 5.39, bezier = "easeOutQuint" })
hl.animation({ leaf = "windows",       enabled = true, speed = 3.79, bezier = "easeOutQuint" })
hl.animation({ leaf = "windowsIn",     enabled = true, speed = 4.1,  bezier = "easeOutQuint", style = "popin 87%" })
hl.animation({ leaf = "windowsOut",    enabled = true, speed = 1.49, bezier = "linear",       style = "popin 87%" })
hl.animation({ leaf = "fadeIn",        enabled = true, speed = 1.73, bezier = "almostLinear" })
hl.animation({ leaf = "fadeOut",       enabled = true, speed = 1.46, bezier = "almostLinear" })
hl.animation({ leaf = "fade",          enabled = true, speed = 3.03, bezier = "quick" })
hl.animation({ leaf = "layers",        enabled = true, speed = 3.81, bezier = "easeOutQuint" })
hl.animation({ leaf = "layersIn",      enabled = true, speed = 4,    bezier = "easeOutQuint", style = "fade" })
hl.animation({ leaf = "layersOut",     enabled = true, speed = 1.5,  bezier = "linear",       style = "fade" })
hl.animation({ leaf = "fadeLayersIn",  enabled = true, speed = 1.79, bezier = "almostLinear" })
hl.animation({ leaf = "fadeLayersOut", enabled = true, speed = 1.39, bezier = "almostLinear" })
hl.animation({ leaf = "fadeSwitch",    enabled = false })
hl.animation({ leaf = "workspaces",    enabled = false })


---------------
---- INPUT ----
---------------

hl.config({
    input = {
        kb_layout  = "tr",
        kb_variant = "",
        kb_model   = "",
        kb_options = "",
        kb_rules   = "",

        follow_mouse = 1,
        sensitivity  = 0, -- -1.0 - 1.0, 0 means no modification.

        touchpad = {
            natural_scroll = false,
        },
    },
})


---------------------
---- KEYBINDINGS ----
---------------------
-- Omarchy layout. Apps use what you have installed instead of Omarchy's menus.

local mainMod = "SUPER"
local function bind(keys, dsp, opts) hl.bind(mainMod .. " + " .. keys, dsp, opts) end
local function run(cmd) return hl.dsp.exec_cmd(cmd) end

-- Apps
bind("RETURN",         run(terminal))
bind("ALT + RETURN",   run(terminal .. " -e tmux new -A -s main"))
bind("SHIFT + RETURN", run(browser))
bind("SHIFT + B",      run(browser))
bind("SHIFT + N",      run(terminal .. " -e nvim"))
bind("SHIFT + D",      run(terminal .. " -e lazygit"))
bind("SPACE",          run(menu))
bind("ESCAPE",         run("command -v hyprshutdown >/dev/null 2>&1 && hyprshutdown || hyprctl dispatch 'hl.dsp.exit()'"))

-- Windows
bind("W",          hl.dsp.window.close())
bind("Q",          hl.dsp.window.close())
bind("J",          hl.dsp.layout("togglesplit")) -- dwindle only
bind("P",          hl.dsp.window.pseudo())
bind("T",          hl.dsp.window.float({ action = "toggle" }))
bind("F",          hl.dsp.window.fullscreen({ mode = "fullscreen" }))
bind("ALT + F",    hl.dsp.window.fullscreen({ mode = "maximized" }))

-- Focus / swap with arrows
for _, d in ipairs({ { "LEFT", "l" }, { "RIGHT", "r" }, { "UP", "u" }, { "DOWN", "d" } }) do
    bind(d[1],             hl.dsp.focus({ direction = d[2] }))
    bind("SHIFT + " .. d[1], hl.dsp.window.swap({ direction = d[2] }))
end

-- Resize with - and = (keycodes, layout independent)
bind("code:20",         hl.dsp.window.resize({ x = -100, y = 0,    relative = true }))
bind("code:21",         hl.dsp.window.resize({ x = 100,  y = 0,    relative = true }))
bind("SHIFT + code:20", hl.dsp.window.resize({ x = 0,    y = -100, relative = true }))
bind("SHIFT + code:21", hl.dsp.window.resize({ x = 0,    y = 100,  relative = true }))

-- Workspaces: SUPER + [0-9] switch, + SHIFT move window, + SHIFT + ALT move silently
for i = 1, 10 do
    local key = i % 10 -- 10 maps to key 0
    bind(tostring(key),                 hl.dsp.focus({ workspace = tostring(i) }))
    bind("SHIFT + " .. key,             hl.dsp.window.move({ workspace = tostring(i) }))
    bind("SHIFT + ALT + " .. key,       hl.dsp.window.move({ workspace = tostring(i), follow = false }))
end
bind("TAB",              hl.dsp.focus({ workspace = "e+1" }))
bind("SHIFT + TAB",      hl.dsp.focus({ workspace = "e-1" }))
bind("CTRL + TAB",       hl.dsp.focus({ workspace = "previous" }))
bind("mouse_down",       hl.dsp.focus({ workspace = "e+1" }))
bind("mouse_up",         hl.dsp.focus({ workspace = "e-1" }))

-- Scratchpad
bind("S",       hl.dsp.workspace.toggle_special("scratchpad"))
bind("ALT + S", hl.dsp.window.move({ workspace = "special:scratchpad", follow = false }))

-- Groups (tabs)
bind("G",       hl.dsp.group.toggle())
bind("ALT + G", hl.dsp.window.move({ out_of_group = true }))
bind("ALT + TAB", hl.dsp.group.next())

-- Cycle windows
hl.bind("ALT + TAB",         hl.dsp.window.cycle_next())
hl.bind("ALT + SHIFT + TAB", hl.dsp.window.cycle_next({ next = false }))

-- Move/resize windows with mainMod + LMB/RMB and dragging
bind("mouse:272", hl.dsp.window.drag(),   { mouse = true })
bind("mouse:273", hl.dsp.window.resize(), { mouse = true })

-- Screenshot a region to the clipboard (grim + slurp + wl-clipboard)
hl.bind("PRINT", run("grim -g \"$(slurp)\" - | wl-copy"))

-- Notifications (mako)
bind("comma",         run("makoctl dismiss"))
bind("SHIFT + comma", run("makoctl dismiss --all"))

-- Multimedia keys for volume and brightness
hl.bind("XF86AudioRaiseVolume",  run("wpctl set-volume -l 1 @DEFAULT_AUDIO_SINK@ 5%+"), { locked = true, repeating = true })
hl.bind("XF86AudioLowerVolume",  run("wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-"),      { locked = true, repeating = true })
hl.bind("XF86AudioMute",         run("wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle"),     { locked = true, repeating = true })
hl.bind("XF86AudioMicMute",      run("wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle"),   { locked = true, repeating = true })
hl.bind("XF86MonBrightnessUp",   run("brightnessctl -e4 -n2 set 5%+"),                  { locked = true, repeating = true })
hl.bind("XF86MonBrightnessDown", run("brightnessctl -e4 -n2 set 5%-"),                  { locked = true, repeating = true })

-- Media keys (playerctl)
hl.bind("XF86AudioNext",  run("playerctl next"),       { locked = true })
hl.bind("XF86AudioPause", run("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioPlay",  run("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioPrev",  run("playerctl previous"),   { locked = true })


--------------------------------
---- WINDOWS AND WORKSPACES ----
--------------------------------

hl.window_rule({
    -- Ignore maximize requests from all apps
    name  = "suppress-maximize-events",
    match = { class = ".*" },

    suppress_event = "maximize",
})

hl.window_rule({
    -- Fix some dragging issues with XWayland
    name  = "fix-xwayland-drags",
    match = {
        class      = "^$",
        title      = "^$",
        xwayland   = true,
        float      = true,
        fullscreen = false,
        pin        = false,
    },

    no_focus = true,
})
