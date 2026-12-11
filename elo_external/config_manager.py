import copy
import json
from pathlib import Path
from typing import Any, Dict, List


CONFIG_DIR = Path.home() / ".elo_external"
PROFILES_FILE = CONFIG_DIR / "profiles.json"
APP_STATE_FILE = CONFIG_DIR / "app_state.json"


DEFAULT_UI_SETTINGS: Dict[str, Any] = {
    "theme": "Obsidian Dark (#0D0D0D)",
    "accent_color": "#FFFFFF",
    "ui_scale": 100,
    "animation_speed": 180,
    "font_size": 13,
}


def default_module_configs() -> Dict[str, Dict[str, Any]]:
    return {
        # VISUALS
        "esp": {
            "enabled": True,
            "color": "#FFFFFF",
            "outline": True,
            "glow": False,
            "text_size": 14,
            "text_color": "#E6E6E6",
            "show_distance": True,
            "visibility": "Always",
            "team_filter": "Enemies Only",
            "style": "Corner Box",
        },
        "bee_esp": {
            "enabled": False,
            "color": "#F5C542",
            "outline": True,
            "glow": True,
            "text_size": 13,
            "text_color": "#FFFFFF",
            "show_distance": True,
            "visibility": "Line of Sight",
            "team_filter": "All",
            "style": "2D Box",
        },
        "metal_esp": {
            "enabled": False,
            "color": "#9AA5B1",
            "outline": True,
            "glow": False,
            "text_size": 13,
            "text_color": "#D0D7DE",
            "show_distance": True,
            "visibility": "Always",
            "team_filter": "All",
            "style": "Tag Only",
        },
        "bed_plates": {
            "enabled": True,
            "color": "#FF5A5F",
            "outline": True,
            "glow": False,
            "text_size": 14,
            "text_color": "#FFFFFF",
            "show_distance": True,
            "visibility": "Always",
            "team_filter": "Enemies Only",
            "style": "Plate Overlay",
        },
        "bed_esp": {
            "enabled": True,
            "color": "#FF6B6B",
            "outline": True,
            "glow": True,
            "text_size": 15,
            "text_color": "#FFFFFF",
            "show_distance": True,
            "visibility": "Always",
            "team_filter": "Enemies Only",
            "style": "3D Wireframe",
        },
        "kit_render": {
            "enabled": False,
            "color": "#7CC6FE",
            "outline": False,
            "glow": False,
            "text_size": 13,
            "text_color": "#EAEAEA",
            "show_distance": False,
            "visibility": "Line of Sight",
            "team_filter": "All",
            "style": "Compact Badge",
        },
        "chest_esp": {
            "enabled": False,
            "color": "#E0A96D",
            "outline": True,
            "glow": False,
            "text_size": 13,
            "text_color": "#F2E9E4",
            "show_distance": True,
            "visibility": "Always",
            "team_filter": "All",
            "style": "2D Box",
        },
        "beehive_esp": {
            "enabled": False,
            "color": "#F6BD60",
            "outline": True,
            "glow": False,
            "text_size": 13,
            "text_color": "#FFFFFF",
            "show_distance": True,
            "visibility": "Always",
            "team_filter": "All",
            "style": "2D Box",
        },
        "arrows": {
            "enabled": True,
            "arrow_color": "#FFFFFF",
            "arrow_outline": True,
            "arrow_glow": False,
            "show_distance": True,
            "distance_on_kit": False,
            "text_color": "#FFFFFF",
            "text_size": 16,
            "text_stroke": True,
            "show_equipped_item": True,
            "item_icon_size": 20,
            "item_stroke": True,
            "item_glow": False,
            "show_armor": True,
            "armor_icon_size": 20,
            "armor_stroke": True,
            "armor_glow": False,
            "show_enchant": True,
            "exclude_teammates": True,
        },
        # COMBAT (UI configuration states only)
        "aim_assist": {
            "enabled": False,
            "mode": "Smooth Profile",
            "strength": 35,
            "fov": 45,
            "priority": "Nearest",
        },
        "killaura": {
            "enabled": False,
            "mode": "Single Target",
            "range": 4.5,
            "cps_cap": 12,
            "swing_style": "Standard",
        },
        "reach": {
            "enabled": False,
            "distance": 3.2,
            "mode": "Static",
            "include_vertical": False,
        },
        "hitboxes": {
            "enabled": False,
            "scale_x": 1.0,
            "scale_y": 1.0,
            "show_bounds": False,
        },
        "hit_reg_adjuster": {
            "enabled": False,
            "sample_window_ms": 40,
            "interpolation": "Linear",
            "log_metrics": True,
        },
        "projectile_aimbot": {
            "enabled": False,
            "arc_preview": True,
            "lead_factor": 50,
            "target_mode": "Closest",
        },
        "bow_assist": {
            "enabled": False,
            "charge_threshold": 80,
            "indicator_style": "Minimal",
            "auto_release": False,
        },
        "velocity": {
            "enabled": False,
            "horizontal_pct": 100,
            "vertical_pct": 100,
            "mode": "Standard",
        },
        # UTILITIES (UI configuration states only)
        "nuker": {
            "enabled": False,
            "target_type": "Beds & Blocks",
            "radius": 4,
            "pattern": "Nearest First",
        },
        "phase_mine": {
            "enabled": False,
            "trigger_mode": "Manual",
            "depth_limit": 2,
            "highlight_target": True,
        },
        "phase_place": {
            "enabled": False,
            "bridge_angle": "Aligned",
            "step_delay_ms": 30,
            "preview_ghost": True,
        },
        "auto_kit": {
            "enabled": False,
            "preferred_kit": "Farmer Cletus",
            "fallback_kit": "Barbarian",
            "announce_loadout": False,
        },
        "fast_break": {
            "enabled": False,
            "speed_multiplier": 1.25,
            "respect_tool_tier": True,
        },
        "fast_place": {
            "enabled": False,
            "interval_ms": 25,
            "block_type": "Wool / Stone",
        },
        "auto_tool": {
            "enabled": False,
            "prefer_shears": True,
            "prefer_pickaxe": True,
            "return_previous_slot": True,
        },
        "free_cam": {
            "enabled": False,
            "move_speed": 1.5,
            "sprint_multiplier": 2.5,
            "lock_player_position": True,
        },
        # CLIENT (Local visual & performance settings)
        "fps_boost": {
            "enabled": True,
            "preset": "Balanced",
            "particle_reduction": 45,
            "background_effects_reduction": 50,
            "animation_reduction": 25,
            "lightweight_rendering": True,
        },
        "no_textures": {
            "enabled": False,
            "texture_visibility": "Solid Flat",
            "preserve_ui": True,
        },
        "blurry_textures": {
            "enabled": False,
            "blur_intensity": 35,
            "preview_mode": "Split View",
        },
        # WORLD
        "world_time": {
            "enabled": False,
            "time_of_day": "Noon",
            "smooth_transition": True,
        },
        "ambient_lighting": {
            "enabled": True,
            "brightness": 1.1,
            "tint_color": "#DCE6F2",
            "fog_density": 15,
        },
    }


class ConfigManager:
    def __init__(self) -> None:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        self.app_state: Dict[str, Any] = {
            "active_profile": "Default",
            "ui": copy.deepcopy(DEFAULT_UI_SETTINGS),
        }
        self.profiles: Dict[str, Dict[str, Dict[str, Any]]] = {
            "Default": default_module_configs(),
            "Ranked BedWars": default_module_configs(),
            "Low-End FPS": default_module_configs(),
        }
        self.load()

    def load(self) -> None:
        if APP_STATE_FILE.exists():
            try:
                loaded_state = json.loads(APP_STATE_FILE.read_text(encoding="utf-8"))
                self.app_state["active_profile"] = loaded_state.get(
                    "active_profile", "Default"
                )
                merged_ui = copy.deepcopy(DEFAULT_UI_SETTINGS)
                merged_ui.update(loaded_state.get("ui", {}))
                self.app_state["ui"] = merged_ui
            except Exception:
                pass

        if PROFILES_FILE.exists():
            try:
                loaded_profiles = json.loads(PROFILES_FILE.read_text(encoding="utf-8"))
                if isinstance(loaded_profiles, dict) and loaded_profiles:
                    normalized: Dict[str, Dict[str, Dict[str, Any]]] = {}
                    for pname, pdata in loaded_profiles.items():
                        base = default_module_configs()
                        for mkey, mval in pdata.items():
                            if mkey in base:
                                base[mkey].update(mval)
                            else:
                                base[mkey] = mval
                        normalized[pname] = base
                    self.profiles = normalized
            except Exception:
                pass

        if self.app_state["active_profile"] not in self.profiles:
            self.app_state["active_profile"] = next(iter(self.profiles.keys()))

    def save_all(self) -> None:
        APP_STATE_FILE.write_text(
            json.dumps(self.app_state, indent=2), encoding="utf-8"
        )
        PROFILES_FILE.write_text(
            json.dumps(self.profiles, indent=2), encoding="utf-8"
        )

    @property
    def active_profile_name(self) -> str:
        return self.app_state["active_profile"]

    @active_profile_name.setter
    def active_profile_name(self, name: str) -> None:
        if name in self.profiles:
            self.app_state["active_profile"] = name
            self.save_all()

    @property
    def active_modules(self) -> Dict[str, Dict[str, Any]]:
        return self.profiles[self.active_profile_name]

    @property
    def ui_settings(self) -> Dict[str, Any]:
        return self.app_state["ui"]

    def get_module(self, module_id: str) -> Dict[str, Any]:
        modules = self.active_modules
        if module_id not in modules:
            modules[module_id] = default_module_configs().get(module_id, {"enabled": False})
        return modules[module_id]

    def set_module_value(self, module_id: str, key: str, value: Any) -> None:
        self.get_module(module_id)[key] = value

    def create_profile(self, name: str) -> bool:
        clean = name.strip()
        if not clean or clean in self.profiles:
            return False
        self.profiles[clean] = copy.deepcopy(self.active_modules)
        self.app_state["active_profile"] = clean
        self.save_all()
        return True

    def export_profile_json(self, file_path: str) -> None:
        payload = {
            "client": "Elo External",
            "profile_name": self.active_profile_name,
            "ui_settings": self.ui_settings,
            "modules": self.active_modules,
        }
        Path(file_path).write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def import_profile_json(self, file_path: str, profile_name: str) -> bool:
        data = json.loads(Path(file_path).read_text(encoding="utf-8"))
        mods = data.get("modules", data)
        if not isinstance(mods, dict):
            return False
        base = default_module_configs()
        for k, v in mods.items():
            if k in base and isinstance(v, dict):
                base[k].update(v)
        clean_name = profile_name.strip() or "Imported Profile"
        unique_name = clean_name
        idx = 2
        while unique_name in self.profiles:
            unique_name = f"{clean_name} ({idx})"
            idx += 1
        self.profiles[unique_name] = base
        self.app_state["active_profile"] = unique_name
        if isinstance(data.get("ui_settings"), dict):
            self.app_state["ui"].update(data["ui_settings"])
        self.save_all()
        return True

    def reset_all(self) -> None:
        self.app_state["ui"] = copy.deepcopy(DEFAULT_UI_SETTINGS)
        for pname in list(self.profiles.keys()):
            self.profiles[pname] = default_module_configs()
        self.save_all()

    def search_entries(self, query: str) -> List[Dict[str, str]]:
        q = query.strip().lower()
        if not q:
            return []
        from module_registry import CATEGORIES, MODULES

        results: List[Dict[str, str]] = []
        cat_lookup = {c["id"]: c["label"] for c in CATEGORIES}
        for mod in MODULES:
            mod_name_match = q in mod["name"].lower() or q in mod["group"].lower()
            matched_settings = [
                s["label"] for s in mod["settings"] if q in s["label"].lower()
            ]
            if mod_name_match or matched_settings:
                detail = (
                    f"Setting: {', '.join(matched_settings[:2])}"
                    if matched_settings and not mod_name_match
                    else f"{cat_lookup.get(mod['category'], '')} · {mod['group']}"
                )
                results.append(
                    {
                        "module_id": mod["id"],
                        "category_id": mod["category"],
                        "name": mod["name"],
                        "detail": detail,
                    }
                )
        return results
