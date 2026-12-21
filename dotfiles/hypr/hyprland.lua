-- =====================================================
-- Hyprland 0.56 - configuración Lua
-- =====================================================

----------------------
-- PROGRAMAS
----------------------

local terminal = "kitty"
local fileManager = "nautilus"
local menu = "wofi --show drun"
local wallpaper = "/home/ruper/fondos/gatito2.jpg"

local mainMod = "SUPER"

----------------------
-- MONITORES
----------------------

hl.monitor({
    output = "eDP-1",
    mode = "preferred",
    position = "1920x1080",
    scale = 1,
})

hl.monitor({
    output = "DP-1",
    mode = "preferred",
    position = "1920x0",
    scale = 1,
})

hl.monitor({
    output = "DP-3",
    mode = "preferred",
    position = "0x0",
    scale = 1,
})

hl.monitor({
    output = "DP-4",
    mode = "preferred",
    position = "1920x0",
    scale = 1,
})

hl.monitor({
    output = "DP-2",
    mode = "preferred",
    position = "0x0",
    scale = 1,
})

hl.monitor({
    output = "HDMI-A-1",
    mode = "1920x1080@60",
    position = "auto",
    scale = 1,
    mirror = "eDP-1",
})

----------------------
-- AUTOSTART
----------------------

hl.on("hyprland.start", function()
    hl.exec_cmd(
        "swaybg -i /home/ruper/fondos/gatito2.jpg -m fill"
    )

    hl.exec_cmd("waybar")
    hl.exec_cmd("swaync")
    hl.exec_cmd("hypridle")
    hl.exec_cmd("hyprsunset")
    -- El botón físico de encendido abre el menú en vez de apagar
    hl.exec_cmd("systemd-inhibit --what=handle-power-key --who=Hyprland --why='Menú de apagado' --mode=block sleep infinity")
end)

----------------------
-- VARIABLES DE ENTORNO
----------------------

hl.env("XCURSOR_SIZE", "24")
hl.env("HYPRCURSOR_SIZE", "24")

----------------------
-- CONFIGURACIÓN GENERAL
----------------------

hl.config({
    general = {
        gaps_in = 2,
        gaps_out = 5,
        border_size = 2,

        col = {
            active_border = {
                colors = {
                    "rgba(7287fdee)",
                    "rgba(1e66f5ee)",
                },
                angle = 45,
            },

            inactive_border = "rgba(595959aa)",
        },

        resize_on_border = false,
        allow_tearing = false,
        layout = "dwindle",
    },

    decoration = {
        rounding = 5,
        active_opacity = 1.0,
        inactive_opacity = 1.0,

        shadow = {
            enabled = true,
            range = 4,
            render_power = 3,
            color = "rgba(1a1a1aee)",
        },

        blur = {
            enabled = true,
            size = 3,
            passes = 1,
            vibrancy = 0.1696,
        },
    },

    animations = {
        enabled = true,
    },

    dwindle = {
        preserve_split = true,
    },

    master = {
        new_status = "master",
    },

    misc = {
        force_default_wallpaper = -1,
        disable_hyprland_logo = true,
    },

    input = {
        kb_layout = "es",
        kb_variant = "",
        kb_model = "",
        kb_options = "",
        kb_rules = "",

        follow_mouse = 1,
        sensitivity = 0,

        touchpad = {
            natural_scroll = false,
            clickfinger_behavior = true, -- clic con 2 dedos = derecho, 3 dedos = central
        },
    },

    gestures = {},
})

----------------------
-- REGLAS DE VENTANAS
----------------------

-- Ignorar las peticiones de "maximizar" de las apps (kitty, navegadores, etc.)
-- para que siempre se abran en mosaico. Sintaxis Lua de Hyprland 0.56+.
hl.window_rule({
    name  = "suppress-maximize-events",
    match = { class = ".*" },
    suppress_event = "maximize",
})

----------------------
-- CURVAS
----------------------

hl.curve("easeOutQuint", {
    type = "bezier",
    points = {
        { 0.23, 1 },
        { 0.32, 1 },
    },
})

hl.curve("easeInOutCubic", {
    type = "bezier",
    points = {
        { 0.65, 0.05 },
        { 0.36, 1 },
    },
})

hl.curve("linear", {
    type = "bezier",
    points = {
        { 0, 0 },
        { 1, 1 },
    },
})

hl.curve("almostLinear", {
    type = "bezier",
    points = {
        { 0.5, 0.5 },
        { 0.75, 1 },
    },
})

hl.curve("quick", {
    type = "bezier",
    points = {
        { 0.15, 0 },
        { 0.1, 1 },
    },
})

----------------------
-- ANIMACIONES
----------------------

hl.animation({
    leaf = "global",
    enabled = true,
    speed = 10,
    bezier = "default",
})

hl.animation({
    leaf = "border",
    enabled = true,
    speed = 5.39,
    bezier = "easeOutQuint",
})

hl.animation({
    leaf = "windows",
    enabled = true,
    speed = 4.79,
    bezier = "easeOutQuint",
})

hl.animation({
    leaf = "windowsIn",
    enabled = true,
    speed = 4.1,
    bezier = "easeOutQuint",
    style = "popin 87%",
})

hl.animation({
    leaf = "windowsOut",
    enabled = true,
    speed = 1.49,
    bezier = "linear",
    style = "popin 87%",
})

hl.animation({
    leaf = "fadeIn",
    enabled = true,
    speed = 1.73,
    bezier = "almostLinear",
})

hl.animation({
    leaf = "fadeOut",
    enabled = true,
    speed = 1.46,
    bezier = "almostLinear",
})

hl.animation({
    leaf = "fade",
    enabled = true,
    speed = 3.03,
    bezier = "quick",
})

hl.animation({
    leaf = "layers",
    enabled = true,
    speed = 3.81,
    bezier = "easeOutQuint",
})

hl.animation({
    leaf = "layersIn",
    enabled = true,
    speed = 4,
    bezier = "easeOutQuint",
    style = "fade",
})

hl.animation({
    leaf = "layersOut",
    enabled = true,
    speed = 1.5,
    bezier = "linear",
    style = "fade",
})

hl.animation({
    leaf = "fadeLayersIn",
    enabled = true,
    speed = 1.79,
    bezier = "almostLinear",
})

hl.animation({
    leaf = "fadeLayersOut",
    enabled = true,
    speed = 1.39,
    bezier = "almostLinear",
})

hl.animation({
    leaf = "workspaces",
    enabled = true,
    speed = 1.94,
    bezier = "almostLinear",
    style = "fade",
})

hl.animation({
    leaf = "workspacesIn",
    enabled = true,
    speed = 1.21,
    bezier = "almostLinear",
    style = "fade",
})

hl.animation({
    leaf = "workspacesOut",
    enabled = true,
    speed = 1.94,
    bezier = "almostLinear",
    style = "fade",
})

----------------------
-- DISPOSITIVO
----------------------

-- Touchpad ELAN de la laptop: más rápido (0 = sin ajuste; rango -1 a 1)
hl.device({
    name = "elan06fa:00-04f3:32b9-touchpad",
    sensitivity = 0.25,
})

-- Deslizar 3 dedos a izquierda o derecha en el touchpad: cambiar de escritorio
hl.gesture({
    fingers = 3,
    direction = "horizontal",
    action = "workspace",
})

----------------------
-- ATAJOS PRINCIPALES
----------------------

hl.bind(
    mainMod .. " + RETURN",
    hl.dsp.exec_cmd(terminal)
)

hl.bind(
    mainMod .. " + W",
    hl.dsp.window.close()
)

hl.bind(
    mainMod .. " + M",
    hl.dsp.exit()
)

hl.bind(
    mainMod .. " + E",
    hl.dsp.exec_cmd(fileManager)
)

hl.bind(
    mainMod .. " + V",
    hl.dsp.window.float({
        action = "toggle",
    })
)

hl.bind(
    mainMod .. " + SPACE",
    hl.dsp.exec_cmd(menu)
)

hl.bind(
    mainMod .. " + P",
    hl.dsp.window.pseudo()
)

hl.bind(
    mainMod .. " + L",
    hl.dsp.exec_cmd("hyprlock")
)

hl.bind(
    mainMod .. " + SHIFT + E",
    hl.dsp.exec_cmd("bemoji")
)

----------------------
-- CAPTURAS
----------------------

hl.bind(
    "PRINT",
    hl.dsp.exec_cmd("hyprshot -m output")
)

hl.bind(
    mainMod .. " + SHIFT + S",
    hl.dsp.exec_cmd("hyprshot -m region")
)

----------------------
-- MOVER EL FOCO
----------------------

hl.bind(
    mainMod .. " + LEFT",
    hl.dsp.focus({
        direction = "l",
    })
)

hl.bind(
    mainMod .. " + RIGHT",
    hl.dsp.focus({
        direction = "r",
    })
)

hl.bind(
    mainMod .. " + UP",
    hl.dsp.focus({
        direction = "u",
    })
)

hl.bind(
    mainMod .. " + DOWN",
    hl.dsp.focus({
        direction = "d",
    })
)

----------------------
-- CAMBIAR DE WORKSPACE
----------------------

for i = 1, 9 do
    hl.bind(
        mainMod .. " + " .. i,
        hl.dsp.focus({
            workspace = i,
        })
    )

    hl.bind(
        mainMod .. " + SHIFT + " .. i,
        hl.dsp.window.move({
            workspace = i,
        })
    )
end

hl.bind(
    mainMod .. " + 0",
    hl.dsp.focus({
        workspace = 10,
    })
)

hl.bind(
    mainMod .. " + SHIFT + 0",
    hl.dsp.window.move({
        workspace = 10,
    })
)

----------------------
-- INTERCAMBIAR VENTANAS
----------------------

hl.bind(
    mainMod .. " + SHIFT + LEFT",
    hl.dsp.window.swap({
        direction = "l",
    })
)

hl.bind(
    mainMod .. " + SHIFT + RIGHT",
    hl.dsp.window.swap({
        direction = "r",
    })
)

hl.bind(
    mainMod .. " + SHIFT + UP",
    hl.dsp.window.swap({
        direction = "u",
    })
)

hl.bind(
    mainMod .. " + SHIFT + DOWN",
    hl.dsp.window.swap({
        direction = "d",
    })
)

----------------------
-- REDIMENSIONAR VENTANAS
----------------------

hl.bind(
    mainMod .. " + ALT + LEFT",
    hl.dsp.window.resize({
        x = -100,
        y = 0,
        relative = true,
    }),
    {
        repeating = true,
    }
)

hl.bind(
    mainMod .. " + ALT + RIGHT",
    hl.dsp.window.resize({
        x = 100,
        y = 0,
        relative = true,
    }),
    {
        repeating = true,
    }
)

hl.bind(
    mainMod .. " + ALT + UP",
    hl.dsp.window.resize({
        x = 0,
        y = -100,
        relative = true,
    }),
    {
        repeating = true,
    }
)

hl.bind(
    mainMod .. " + ALT + DOWN",
    hl.dsp.window.resize({
        x = 0,
        y = 100,
        relative = true,
    }),
    {
        repeating = true,
    }
)

----------------------
-- CAMBIAR WORKSPACE CON TAB
----------------------

hl.bind(
    mainMod .. " + TAB",
    hl.dsp.focus({
        workspace = "e+1",
    })
)

hl.bind(
    mainMod .. " + SHIFT + TAB",
    hl.dsp.focus({
        workspace = "e-1",
    })
)

----------------------
-- RATÓN
----------------------

hl.bind(
    mainMod .. " + mouse:272",
    hl.dsp.window.drag(),
    {
        mouse = true,
    }
)

hl.bind(
    mainMod .. " + mouse:273",
    hl.dsp.window.resize(),
    {
        mouse = true,
    }
)

----------------------
-- VOLUMEN
----------------------

hl.bind(
    "XF86AudioRaiseVolume",
    hl.dsp.exec_cmd("wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%+"),
    {
        locked = true,
        repeating = true,
    }
)

hl.bind(
    "XF86AudioLowerVolume",
    hl.dsp.exec_cmd("wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-"),
    {
        locked = true,
        repeating = true,
    }
)

hl.bind(
    "XF86AudioMute",
    hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle"),
    {
        locked = true,
        repeating = true,
    }
)

hl.bind(
    "XF86AudioMicMute",
    hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle"),
    {
        locked = true,
        repeating = true,
    }
)

----------------------
-- BRILLO
----------------------

hl.bind(
    "XF86MonBrightnessUp",
    hl.dsp.exec_cmd("brightnessctl s 10%+"),
    {
        locked = true,
        repeating = true,
    }
)

hl.bind(
    "XF86MonBrightnessDown",
    hl.dsp.exec_cmd("brightnessctl s 10%-"),
    {
        locked = true,
        repeating = true,
    }
)

----------------------
-- BOTÓN DE ENCENDIDO
----------------------
-- Requiere HandlePowerKey=ignore en logind para que no apague directamente

hl.bind(
    "XF86PowerOff",
    hl.dsp.exec_cmd("~/.config/waybar/scripts/session-panel.py --center")
)

----------------------
-- MULTIMEDIA
----------------------

hl.bind(
    "XF86AudioNext",
    hl.dsp.exec_cmd("playerctl next"),
    {
        locked = true,
    }
)

hl.bind(
    "XF86AudioPause",
    hl.dsp.exec_cmd("playerctl play-pause"),
    {
        locked = true,
    }
)

hl.bind(
    "XF86AudioPlay",
    hl.dsp.exec_cmd("playerctl play-pause"),
    {
        locked = true,
    }
)

hl.bind(
    "XF86AudioPrev",
    hl.dsp.exec_cmd("playerctl previous"),
    {
        locked = true,
    }
)

hl.bind(
    mainMod .. " + F",
    hl.dsp.window.fullscreen()
)

