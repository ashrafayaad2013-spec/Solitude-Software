from typing import Any, Dict, List


CATEGORIES: List[Dict[str, str]] = [
    {"id": "visuals", "label": "Visuals", "icon": "eye"},
    {"id": "combat", "label": "Combat", "icon": "crosshair"},
    {"id": "world", "label": "World", "icon": "globe"},
    {"id": "utilities", "label": "Utilities", "icon": "wrench"},
    {"id": "client", "label": "Client", "icon": "cpu"},
    {"id": "settings", "label": "Settings", "icon": "sliders"},
]


def _standard_esp_settings(default_style: str = "2D Box") -> List[Dict[str, Any]]:
    return [
        {"key": "color", "label": "ESP Color", "type": "color"},
        {"key": "outline", "label": "Outline", "type": "toggle"},
        {"key": "glow", "label": "Glow", "type": "toggle"},
        {"key": "text_size", "label": "Text Size", "type": "slider", "min": 10, "max": 28, "unit": " px"},
        {"key": "text_color", "label": "Text Color", "type": "color"},
        {"key": "show_distance", "label": "Distance Display", "type": "toggle"},
        {
            "key": "visibility",
            "label": "Visibility Options",
            "type": "dropdown",
            "options": ["Always", "Line of Sight", "Proximity"],
        },
        {
            "key": "team_filter",
            "label": "Team Filtering",
            "type": "dropdown",
            "options": ["Enemies Only", "Teammates Only", "All"],
        },
        {
            "key": "style",
            "label": "Custom Style",
            "type": "dropdown",
            "options": ["2D Box", "Corner Box", "3D Wireframe", "Plate Overlay", "Tag Only", "Compact Badge"],
            "default_hint": default_style,
        },
    ]


MODULES: List[Dict[str, Any]] = [
    # ================= VISUALS =================
    {
        "id": "esp",
        "name": "ESP",
        "category": "visuals",
        "group": "Entities",
        "subtitle": "Player & entity overlay styling options",
        "settings": _standard_esp_settings("Corner Box"),
    },
    {
        "id": "bee_esp",
        "name": "Bee ESP",
        "category": "visuals",
        "group": "Entities",
        "subtitle": "Highlight active bees in the arena",
        "settings": _standard_esp_settings("2D Box"),
    },
    {
        "id": "kit_render",
        "name": "KitRender",
        "category": "visuals",
        "group": "Entities",
        "subtitle": "Display equipped kit indicators and labels",
        "settings": _standard_esp_settings("Compact Badge"),
    },
    {
        "id": "arrows",
        "name": "Arrows",
        "category": "visuals",
        "group": "Indicators",
        "subtitle": "Directional indicators, distance readouts, and gear badges",
        "settings": [
            {"key": "arrow_color", "label": "Arrow Color", "type": "color"},
            {"key": "arrow_outline", "label": "Arrow Outline", "type": "toggle"},
            {"key": "arrow_glow", "label": "Arrow Glow", "type": "toggle"},
            {"key": "show_distance", "label": "Show Distance", "type": "toggle"},
            {"key": "distance_on_kit", "label": "Distance on Kit", "type": "toggle"},
            {"key": "text_color", "label": "Text Color", "type": "color"},
            {"key": "text_size", "label": "Text Size", "type": "slider", "min": 10, "max": 32, "unit": " px"},
            {"key": "text_stroke", "label": "Text Stroke", "type": "toggle"},
            {"key": "show_equipped_item", "label": "Show Equipped Item", "type": "toggle"},
            {"key": "item_icon_size", "label": "Item Icon Size", "type": "slider", "min": 12, "max": 36, "unit": " px"},
            {"key": "item_stroke", "label": "Item Stroke", "type": "toggle"},
            {"key": "item_glow", "label": "Item Glow", "type": "toggle"},
            {"key": "show_armor", "label": "Show Armor", "type": "toggle"},
            {"key": "armor_icon_size", "label": "Armor Icon Size", "type": "slider", "min": 12, "max": 36, "unit": " px"},
            {"key": "armor_stroke", "label": "Armor Stroke", "type": "toggle"},
            {"key": "armor_glow", "label": "Armor Glow", "type": "toggle"},
            {"key": "show_enchant", "label": "Show Enchant", "type": "toggle"},
            {"key": "exclude_teammates", "label": "Exclude Teammates", "type": "toggle"},
        ],
    },
    {
        "id": "bed_plates",
        "name": "BedPlates",
        "category": "visuals",
        "group": "Objectives & Nodes",
        "subtitle": "Floating header plates above team beds",
        "settings": _standard_esp_settings("Plate Overlay"),
    },
    {
        "id": "bed_esp",
        "name": "BedESP",
        "category": "visuals",
        "group": "Objectives & Nodes",
        "subtitle": "Outline and highlight enemy or team beds",
        "settings": _standard_esp_settings("3D Wireframe"),
    },
    {
        "id": "chest_esp",
        "name": "ChestESP",
        "category": "visuals",
        "group": "Objectives & Nodes",
        "subtitle": "Locate storage chests across islands",
        "settings": _standard_esp_settings("2D Box"),
    },
    {
        "id": "metal_esp",
        "name": "Metal ESP",
        "category": "visuals",
        "group": "Objectives & Nodes",
        "subtitle": "Track iron and metal resource spawners",
        "settings": _standard_esp_settings("Tag Only"),
    },
    {
        "id": "beehive_esp",
        "name": "BeehiveESP",
        "category": "visuals",
        "group": "Objectives & Nodes",
        "subtitle": "Highlight beehives and honey nodes",
        "settings": _standard_esp_settings("2D Box"),
    },

    # ================= COMBAT (UI Configuration Mockups Only) =================
    {
        "id": "aim_assist",
        "name": "Aim Assist",
        "category": "combat",
        "group": "Targeting Config",
        "subtitle": "UI configuration mockup for aim smoothing preferences",
        "settings": [
            {"key": "mode", "label": "Assist Profile", "type": "dropdown", "options": ["Smooth Profile", "Subtle", "Precision"]},
            {"key": "strength", "label": "Smoothing Strength", "type": "slider", "min": 0, "max": 100, "unit": "%"},
            {"key": "fov", "label": "Field of View", "type": "slider", "min": 10, "max": 180, "unit": "°"},
            {"key": "priority", "label": "Priority Filter", "type": "dropdown", "options": ["Nearest", "Lowest Health", "Center Screen"]},
        ],
    },
    {
        "id": "projectile_aimbot",
        "name": "Projectile Aimbot",
        "category": "combat",
        "group": "Targeting Config",
        "subtitle": "UI configuration mockup for projectile trajectory settings",
        "settings": [
            {"key": "arc_preview", "label": "Trajectory Preview", "type": "toggle"},
            {"key": "lead_factor", "label": "Lead Compensation", "type": "slider", "min": 0, "max": 100, "unit": "%"},
            {"key": "target_mode", "label": "Target Selection", "type": "dropdown", "options": ["Closest", "Highest Threat"]},
        ],
    },
    {
        "id": "bow_assist",
        "name": "Bow Assist",
        "category": "combat",
        "group": "Targeting Config",
        "subtitle": "UI configuration mockup for ranged draw indicators",
        "settings": [
            {"key": "charge_threshold", "label": "Charge Threshold", "type": "slider", "min": 25, "max": 100, "unit": "%"},
            {"key": "indicator_style", "label": "HUD Indicator", "type": "dropdown", "options": ["Minimal", "Reticle Arc", "Numeric"]},
            {"key": "auto_release", "label": "Release Cue", "type": "toggle"},
        ],
    },
    {
        "id": "killaura",
        "name": "Killaura",
        "category": "combat",
        "group": "Melee & Hit Config",
        "subtitle": "UI configuration mockup only — no automated attacks",
        "settings": [
            {"key": "mode", "label": "Aura Mode", "type": "dropdown", "options": ["Single Target", "Multi Cycle", "Priority"]},
            {"key": "range", "label": "Display Radius", "type": "slider", "min": 1, "max": 8, "unit": "m"},
            {"key": "cps_cap", "label": "Click Rate Preset", "type": "slider", "min": 4, "max": 20, "unit": " CPS"},
            {"key": "swing_style", "label": "Animation Style", "type": "dropdown", "options": ["Standard", "Compact", "Sweep"]},
        ],
    },
    {
        "id": "reach",
        "name": "Reach",
        "category": "combat",
        "group": "Melee & Hit Config",
        "subtitle": "UI configuration mockup only — no hit manipulation",
        "settings": [
            {"key": "distance", "label": "Range Preset", "type": "slider", "min": 2, "max": 6, "unit": "m"},
            {"key": "mode", "label": "Range Mode", "type": "dropdown", "options": ["Static", "Dynamic"]},
            {"key": "include_vertical", "label": "Vertical Axis", "type": "toggle"},
        ],
    },
    {
        "id": "hitboxes",
        "name": "Hitboxes",
        "category": "combat",
        "group": "Melee & Hit Config",
        "subtitle": "UI configuration mockup for bounding box display",
        "settings": [
            {"key": "scale_x", "label": "Width Scale", "type": "slider", "min": 1, "max": 3, "unit": "x"},
            {"key": "scale_y", "label": "Height Scale", "type": "slider", "min": 1, "max": 3, "unit": "x"},
            {"key": "show_bounds", "label": "Show Wire Bounds", "type": "toggle"},
        ],
    },
    {
        "id": "hit_reg_adjuster",
        "name": "Hit-Reg Adjuster",
        "category": "combat",
        "group": "Network & Knockback",
        "subtitle": "UI configuration mockup for telemetry sampling windows",
        "settings": [
            {"key": "sample_window_ms", "label": "Sample Window", "type": "slider", "min": 10, "max": 120, "unit": " ms"},
            {"key": "interpolation", "label": "Smoothing Curve", "type": "dropdown", "options": ["Linear", "Cubic", "Adaptive"]},
            {"key": "log_metrics", "label": "Log Frame Timing", "type": "toggle"},
        ],
    },
    {
        "id": "velocity",
        "name": "Velocity",
        "category": "combat",
        "group": "Network & Knockback",
        "subtitle": "UI configuration mockup for knockback display presets",
        "settings": [
            {"key": "horizontal_pct", "label": "Horizontal Factor", "type": "slider", "min": 0, "max": 100, "unit": "%"},
            {"key": "vertical_pct", "label": "Vertical Factor", "type": "slider", "min": 0, "max": 100, "unit": "%"},
            {"key": "mode", "label": "Preset Mode", "type": "dropdown", "options": ["Standard", "Reduced", "Balanced"]},
        ],
    },

    # ================= WORLD =================
    {
        "id": "ambient_lighting",
        "name": "Ambient Lighting",
        "category": "world",
        "group": "Atmosphere",
        "subtitle": "Adjust scene brightness, tint, and atmospheric depth",
        "settings": [
            {"key": "brightness", "label": "Brightness Level", "type": "slider", "min": 0, "max": 5, "unit": "x"},
            {"key": "tint_color", "label": "Ambient Tint", "type": "color"},
            {"key": "fog_density", "label": "Fog Density", "type": "slider", "min": 0, "max": 100, "unit": "%"},
        ],
    },
    {
        "id": "world_time",
        "name": "World Time",
        "category": "world",
        "group": "Atmosphere",
        "subtitle": "Choose preferred visual time-of-day lighting preset",
        "settings": [
            {"key": "time_of_day", "label": "Time Preset", "type": "dropdown", "options": ["Dawn", "Noon", "Sunset", "Midnight"]},
            {"key": "smooth_transition", "label": "Smooth Transition", "type": "toggle"},
        ],
    },

    # ================= UTILITIES (Configuration Experience Only) =================
    {
        "id": "auto_kit",
        "name": "Auto Kit",
        "category": "utilities",
        "group": "Loadout & Inventory",
        "subtitle": "Save preferred BedWars kit selection presets",
        "settings": [
            {"key": "preferred_kit", "label": "Primary Kit", "type": "dropdown", "options": ["Farmer Cletus", "Barbarian", "Builder", "Aery", "Melody"]},
            {"key": "fallback_kit", "label": "Backup Kit", "type": "dropdown", "options": ["Barbarian", "Builder", "Aery", "Archer"]},
            {"key": "announce_loadout", "label": "Show Loadout Banner", "type": "toggle"},
        ],
    },
    {
        "id": "auto_tool",
        "name": "AutoTool",
        "category": "utilities",
        "group": "Loadout & Inventory",
        "subtitle": "Configure tool slot mapping preferences",
        "settings": [
            {"key": "prefer_shears", "label": "Wool Shear Slot", "type": "toggle"},
            {"key": "prefer_pickaxe", "label": "Pickaxe Slot", "type": "toggle"},
            {"key": "return_previous_slot", "label": "Restore Slot", "type": "toggle"},
        ],
    },
    {
        "id": "fast_break",
        "name": "FastBreak",
        "category": "utilities",
        "group": "Block & Building",
        "subtitle": "Configuration panel only — no block breaking exploits",
        "settings": [
            {"key": "speed_multiplier", "label": "UI Speed Preset", "type": "slider", "min": 1, "max": 3, "unit": "x"},
            {"key": "respect_tool_tier", "label": "Match Tool Tier", "type": "toggle"},
        ],
    },
    {
        "id": "fast_place",
        "name": "FastPlace",
        "category": "utilities",
        "group": "Block & Building",
        "subtitle": "Configuration panel only — no placement exploits",
        "settings": [
            {"key": "interval_ms", "label": "Cadence Preset", "type": "slider", "min": 10, "max": 120, "unit": " ms"},
            {"key": "block_type", "label": "Preferred Block", "type": "dropdown", "options": ["Wool / Stone", "Blastproof", "Wood"]},
        ],
    },
    {
        "id": "nuker",
        "name": "Nuker",
        "category": "utilities",
        "group": "Block & Building",
        "subtitle": "Configuration panel only — no automated area destruction",
        "settings": [
            {"key": "target_type", "label": "Target Category", "type": "dropdown", "options": ["Beds & Blocks", "Defense Layers", "Ores"]},
            {"key": "radius", "label": "Display Radius", "type": "slider", "min": 1, "max": 8, "unit": "m"},
            {"key": "pattern", "label": "Order Strategy", "type": "dropdown", "options": ["Nearest First", "Layer Priority"]},
        ],
    },
    {
        "id": "phase_mine",
        "name": "PhaseMine",
        "category": "utilities",
        "group": "Phase & Camera",
        "subtitle": "Configuration panel only — no wall-clipping exploits",
        "settings": [
            {"key": "trigger_mode", "label": "Trigger Mode", "type": "dropdown", "options": ["Manual", "Hold Key"]},
            {"key": "depth_limit", "label": "Depth Preset", "type": "slider", "min": 1, "max": 5, "unit": "m"},
            {"key": "highlight_target", "label": "Highlight Target", "type": "toggle"},
        ],
    },
    {
        "id": "phase_place",
        "name": "PhasePlace",
        "category": "utilities",
        "group": "Phase & Camera",
        "subtitle": "Configuration panel only — no placement exploits",
        "settings": [
            {"key": "bridge_angle", "label": "Alignment Mode", "type": "dropdown", "options": ["Aligned", "Diagonal", "Free"]},
            {"key": "step_delay_ms", "label": "Step Interval", "type": "slider", "min": 10, "max": 100, "unit": " ms"},
            {"key": "preview_ghost", "label": "Ghost Preview", "type": "toggle"},
        ],
    },
    {
        "id": "free_cam",
        "name": "Free Cam",
        "category": "utilities",
        "group": "Phase & Camera",
        "subtitle": "Configuration panel for spectator camera preferences",
        "settings": [
            {"key": "move_speed", "label": "Camera Speed", "type": "slider", "min": 1, "max": 8, "unit": "x"},
            {"key": "sprint_multiplier", "label": "Sprint Boost", "type": "slider", "min": 1, "max": 5, "unit": "x"},
            {"key": "lock_player_position", "label": "Anchor Origin", "type": "toggle"},
        ],
    },

    # ================= CLIENT (Legitimate Local Visual & Performance) =================
    {
        "id": "fps_boost",
        "name": "FPS Boost",
        "category": "client",
        "group": "Performance",
        "subtitle": "Local frame-rate presets and effect reduction controls",
        "settings": [
            {
                "key": "preset",
                "label": "Performance Preset",
                "type": "dropdown",
                "options": ["Ultra Low", "Balanced", "High Clarity", "Custom"],
            },
            {
                "key": "particle_reduction",
                "label": "Particle Reduction",
                "type": "slider",
                "min": 0,
                "max": 100,
                "unit": "%",
            },
            {
                "key": "background_effects_reduction",
                "label": "Background Effects Reduction",
                "type": "slider",
                "min": 0,
                "max": 100,
                "unit": "%",
            },
            {
                "key": "animation_reduction",
                "label": "Animation Reduction",
                "type": "slider",
                "min": 0,
                "max": 100,
                "unit": "%",
            },
            {
                "key": "lightweight_rendering",
                "label": "Lightweight Rendering",
                "type": "toggle",
            },
        ],
    },
    {
        "id": "no_textures",
        "name": "No Textures",
        "category": "client",
        "group": "Texture Overrides",
        "subtitle": "Simplify surface textures locally with one-click restore",
        "settings": [
            {
                "key": "texture_visibility",
                "label": "Texture Visibility",
                "type": "dropdown",
                "options": ["Solid Flat", "Wireframe Hint", "Default Textures"],
            },
            {
                "key": "preserve_ui",
                "label": "Preserve HUD & Icons",
                "type": "toggle",
            },
            {
                "key": "restore_default_btn",
                "label": "Restore Default Appearance",
                "type": "action_button",
                "button_text": "Restore Default Appearance",
            },
        ],
    },
    {
        "id": "blurry_textures",
        "name": "Blurry Textures",
        "category": "client",
        "group": "Texture Overrides",
        "subtitle": "Soften distant or low-detail surfaces locally",
        "settings": [
            {
                "key": "blur_intensity",
                "label": "Blur Intensity",
                "type": "slider",
                "min": 0,
                "max": 100,
                "unit": "%",
            },
            {
                "key": "preview_mode",
                "label": "Preview Settings",
                "type": "dropdown",
                "options": ["Split View", "Full Viewport", "Live Swatch"],
            },
            {
                "key": "preview_btn",
                "label": "Preview Blur Swatch",
                "type": "action_button",
                "button_text": "Preview Blur Swatch",
            },
        ],
    },
]


def get_category_counts() -> Dict[str, int]:
    counts: Dict[str, int] = {c["id"]: 0 for c in CATEGORIES}
    for mod in MODULES:
        cid = mod["category"]
        if cid in counts:
            counts[cid] += 1
    counts["settings"] = 4
    return counts


def get_modules_by_category(category_id: str) -> List[Dict[str, Any]]:
    return [m for m in MODULES if m["category"] == category_id]
