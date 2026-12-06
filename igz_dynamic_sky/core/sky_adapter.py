# SPDX-License-Identifier: GPL-3.0-or-later
"""Dynamic Sky — core color/time logic and IngeTrazo viewport adapter."""

from __future__ import annotations

import colorsys
from typing import Any

DEFAULT_SKY_01: tuple[float, float, float] = (0.925, 0.935, 0.945)
DEFAULT_HORIZON_01: tuple[float, float, float] = (1.0, 1.0, 1.0)
DEFAULT_GROUND_01: tuple[float, float, float] = (0.815, 0.82, 0.815)

SKY_PRESETS: dict[str, dict[str, Any]] = {
    "custom": {
        "label": "Custom",
        "hour": None,
        "sky_type": None,
        "sky_model": "standard",
    },
    "dawn": {
        "label": "Dawn (06:30)",
        "hour": 6.5,
        "sky_type": "gradient",
        "sky_model": "standard",
    },
    "morning": {
        "label": "Morning (09:00)",
        "hour": 9.0,
        "sky_type": "gradient",
        "sky_model": "standard",
    },
    "noon": {
        "label": "Noon (12:00)",
        "hour": 12.0,
        "sky_type": "gradient",
        "sky_model": "standard",
    },
    "afternoon": {
        "label": "Afternoon (15:30)",
        "hour": 15.5,
        "sky_type": "gradient",
        "sky_model": "standard",
    },
    "dusk": {
        "label": "Dusk (18:15)",
        "hour": 18.25,
        "sky_type": "gradient",
        "sky_model": "standard",
    },
    "night": {
        "label": "Night (22:00)",
        "hour": 22.0,
        "sky_type": "solid",
        "sky_model": "standard",
    },
    "cie_clear_midday": {
        "label": "CIE Clear Sky (12:00)",
        "hour": 12.0,
        "sky_type": "gradient",
        "sky_model": "cie_clear",
    },
    "cie_clear_low_sun": {
        "label": "CIE Clear Low Sun (17:00)",
        "hour": 17.0,
        "sky_type": "gradient",
        "sky_model": "cie_clear",
    },
    "cie_overcast_day": {
        "label": "CIE Overcast Day (12:00)",
        "hour": 12.0,
        "sky_type": "gradient",
        "sky_model": "cie_overcast",
    },
    "cie_overcast_dusk": {
        "label": "CIE Overcast Dusk (18:00)",
        "hour": 18.0,
        "sky_type": "gradient",
        "sky_model": "cie_overcast",
    },
}


def clamp(value: float, low: float, high: float) -> float:
    """Clamps a numeric value to [low, high]."""
    return max(low, min(high, value))


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * clamp(t, 0.0, 1.0)


def _lerp_rgb(
    c1: tuple[float, float, float],
    c2: tuple[float, float, float],
    t: float,
) -> tuple[float, float, float]:
    k = clamp(t, 0.0, 1.0)
    return (
        _lerp(c1[0], c2[0], k),
        _lerp(c1[1], c2[1], k),
        _lerp(c1[2], c2[2], k),
    )


def format_hour_hhmm(hour: float) -> str:
    """Formats decimal hour (0.0..23.99) as HH:MM."""
    h_clamped = clamp(float(hour), 0.0, 23.99)
    hours = int(h_clamped)
    minutes = int(round((h_clamped - hours) * 60.0))
    if minutes >= 60:
        minutes = 0
        hours = min(23, hours + 1)
    return f"{hours:02d}:{minutes:02d}"


def daylight_factor_from_hour(hour: float) -> float:
    """Returns a smooth 0.0..1.0 daylight factor across the 24-hour cycle."""
    h = clamp(float(hour), 0.0, 24.0)
    if h <= 5.0 or h >= 20.0:
        return 0.0
    if 5.0 < h < 7.5:
        return (h - 5.0) / 2.5
    if 7.5 <= h <= 16.5:
        return 1.0
    return (20.0 - h) / 3.5


def kelvin_from_hour(hour: float, sky_model: str = "standard") -> float:
    """Maps time of day (0..24h) and CIE model to color temperature in Kelvin."""
    day_f = daylight_factor_from_hour(hour)
    if sky_model == "cie_clear":
        return clamp(2600.0 + day_f * 4900.0, 2000.0, 9000.0)
    if sky_model == "cie_overcast":
        return clamp(4800.0 + day_f * 1700.0, 2000.0, 9000.0)
    return clamp(2200.0 + day_f * 5400.0, 2000.0, 9000.0)


def _rgb01_to_255(rgb01: tuple[float, float, float]) -> tuple[int, int, int]:
    return (
        int(round(clamp(rgb01[0] * 255.0, 0.0, 255.0))),
        int(round(clamp(rgb01[1] * 255.0, 0.0, 255.0))),
        int(round(clamp(rgb01[2] * 255.0, 0.0, 255.0))),
    )


def compute_sky_colors(
    hour: float,
    sky_type: str = "gradient",
    sky_model: str = "standard",
) -> tuple[tuple[int, int, int], tuple[int, int, int], float]:
    """Computes (sky_rgb, horizon_rgb, kelvin) for a given hour and sky model."""
    kelvin = kelvin_from_hour(hour, sky_model=sky_model)
    day_f = daylight_factor_from_hour(hour)

    if sky_model == "cie_clear":
        # CIE Clear Sky: deeper upper sky and brighter, slightly hazy horizon
        dark_sky = (0.05, 0.09, 0.19)
        dark_hor = (0.12, 0.18, 0.30)
        low_sky = (0.18, 0.32, 0.58)
        low_hor = (0.94, 0.62, 0.34)
        high_sky = (0.19, 0.45, 0.82)
        high_hor = (0.76, 0.88, 0.99)
    elif sky_model == "cie_overcast":
        # CIE Overcast Sky: diffuse luminance gradient from darker zenith to brighter horizon
        dark_sky = (0.11, 0.13, 0.16)
        dark_hor = (0.18, 0.21, 0.25)
        low_sky = (0.36, 0.40, 0.46)
        low_hor = (0.58, 0.60, 0.63)
        high_sky = (0.52, 0.57, 0.63)
        high_hor = (0.78, 0.81, 0.85)
    else:
        dark_sky = (0.04, 0.07, 0.14)
        dark_hor = (0.08, 0.13, 0.24)
        low_sky = (0.24, 0.34, 0.56)
        low_hor = (0.95, 0.56, 0.25)
        high_sky = (0.29, 0.53, 0.85)
        high_hor = (0.74, 0.85, 0.97)

    if day_f < 0.35:
        t = day_f / 0.35
        sky_01 = _lerp_rgb(dark_sky, low_sky, t)
        hor_01 = _lerp_rgb(dark_hor, low_hor, t)
    else:
        t = (day_f - 0.35) / 0.65
        sky_01 = _lerp_rgb(low_sky, high_sky, t)
        hor_01 = _lerp_rgb(low_hor, high_hor, t)

    if sky_type == "solid":
        hor_01 = sky_01

    return _rgb01_to_255(sky_01), _rgb01_to_255(hor_01), kelvin


def compute_ground_rgb(
    ref_ground_rgb: tuple[int, int, int],
    hour: float,
    sky_model: str = "standard",
) -> tuple[int, int, int]:
    """Adjusts reference ground RGB in HLS according to daylight factor and sky model."""
    day_f = daylight_factor_from_hour(hour)
    lightness_scale = _lerp(0.35, 1.05, day_f)
    sat_scale = _lerp(0.55, 1.0, day_f)

    if sky_model == "cie_overcast":
        # Diffused overcast light reduces chroma slightly and softens contrast
        sat_scale *= 0.72
        lightness_scale = _lerp(0.45, 0.96, day_f)
    elif sky_model == "cie_clear":
        sat_scale = clamp(sat_scale * 1.05, 0.0, 1.0)

    r = clamp(ref_ground_rgb[0] / 255.0, 0.0, 1.0)
    g = clamp(ref_ground_rgb[1] / 255.0, 0.0, 1.0)
    b = clamp(ref_ground_rgb[2] / 255.0, 0.0, 1.0)

    hue, lightness, saturation = colorsys.rgb_to_hls(r, g, b)
    adj_l = clamp(lightness * lightness_scale, 0.04, 0.92)
    adj_s = clamp(saturation * sat_scale, 0.0, 1.0)

    nr, ng, nb = colorsys.hls_to_rgb(hue, adj_l, adj_s)
    return _rgb01_to_255((nr, ng, nb))


def compute_ground_gradient_rgb(
    ground_rgb: tuple[int, int, int],
    hour: float,
) -> tuple[int, int, int]:
    """Computes a subtle secondary ground tone in HSL for a soft ground gradient."""
    day_f = daylight_factor_from_hour(hour)
    darkness = 1.0 - day_f

    r = clamp(ground_rgb[0] / 255.0, 0.0, 1.0)
    g = clamp(ground_rgb[1] / 255.0, 0.0, 1.0)
    b = clamp(ground_rgb[2] / 255.0, 0.0, 1.0)

    hue, lightness, saturation = colorsys.rgb_to_hls(r, g, b)
    delta_l = 0.05 + darkness * 0.07
    grad_l = clamp(lightness + delta_l, 0.06, 0.95)
    grad_s = clamp(saturation * 0.92, 0.0, 1.0)

    nr, ng, nb = colorsys.hls_to_rgb(hue, grad_l, grad_s)
    return _rgb01_to_255((nr, ng, nb))


def rgb255_to_01(rgb: tuple[int, int, int]) -> tuple[float, float, float]:
    """Converts an integer RGB (0..255) tuple to normalized (0.0..1.0) floats."""
    return (
        round(clamp(rgb[0] / 255.0, 0.0, 1.0), 4),
        round(clamp(rgb[1] / 255.0, 0.0, 1.0), 4),
        round(clamp(rgb[2] / 255.0, 0.0, 1.0), 4),
    )


def _get_main_window(app: Any) -> Any:
    if app is None:
        return None
    win = getattr(app, "open_window", None)
    if win is not None:
        return win
    win = getattr(app, "window", None)
    if win is not None:
        return win
    get_win = getattr(app, "get_main_window", None)
    if callable(get_win):
        try:
            return get_win()
        except Exception:
            return None
    return None


def read_shadow_time(app: Any) -> float | None:
    """Attempts to read time-of-day hour (0..24) from IngeTrazo shadows panel."""
    win = _get_main_window(app)
    panel = getattr(win, "shadows_panel", None) if win is not None else None
    if panel is None:
        return None

    for attr in ("hour", "time_of_day", "sun_hour"):
        val = getattr(panel, attr, None)
        if isinstance(val, (int, float)):
            return clamp(float(val), 0.0, 23.99)

    for widget_name in ("sp_hour", "hour_spin", "time_spin", "sl_hour"):
        w = getattr(panel, widget_name, None)
        if w is not None and hasattr(w, "value") and callable(w.value):
            try:
                return clamp(float(w.value()), 0.0, 23.99)
            except Exception:
                pass
    return None


def _coerce_rgb(raw: Any, fallback: tuple[int, int, int]) -> tuple[int, int, int]:
    if isinstance(raw, (list, tuple)) and len(raw) >= 3:
        return (
            int(round(clamp(float(raw[0]), 0.0, 255.0))),
            int(round(clamp(float(raw[1]), 0.0, 255.0))),
            int(round(clamp(float(raw[2]), 0.0, 255.0))),
        )
    return fallback


def resolve_sky_state(params: dict[str, Any], app: Any = None) -> dict[str, Any]:
    """Resolves complete sky and ground state from panel parameters."""
    preset_key = str(params.get("preset") or "custom")
    preset = SKY_PRESETS.get(preset_key, SKY_PRESETS["custom"])

    sky_model = str(params.get("sky_model") or "standard")
    if preset_key != "custom" and preset.get("sky_model"):
        sky_model = str(preset["sky_model"])

    hour = float(params.get("hour", 7.0))
    if preset_key == "custom" and params.get("sync_shadows") and app is not None:
        shadow_h = read_shadow_time(app)
        if shadow_h is not None:
            hour = shadow_h

    if preset_key != "custom" and preset.get("hour") is not None:
        hour = float(preset["hour"])

    hour = clamp(hour, 0.0, 23.99)

    sky_type = str(params.get("sky_type") or "gradient")
    if preset_key != "custom" and preset.get("sky_type"):
        sky_type = str(preset["sky_type"])

    dynamic_sky = str(params.get("dynamic_sky") or "enable")
    custom_sky_enabled = bool(params.get("custom_sky_enabled", False))
    dynamic_ground = str(params.get("dynamic_ground") or "none")
    force_ground_static = bool(params.get("force_ground_static", False))
    update_style = bool(params.get("update_style", False))

    ref_ground_rgb = _coerce_rgb(params.get("reference_ground_rgb"), (68, 92, 58))

    sky_rgb, horizon_rgb, kelvin = compute_sky_colors(
        hour, sky_type=sky_type, sky_model=sky_model
    )
    if custom_sky_enabled and sky_type != "none":
        sky_rgb = _coerce_rgb(params.get("custom_sky_rgb"), sky_rgb)
        horizon_rgb = (
            _coerce_rgb(params.get("custom_horizon_rgb"), horizon_rgb)
            if sky_type == "gradient"
            else sky_rgb
        )

    if force_ground_static and dynamic_ground != "none":
        ground_rgb: tuple[int, int, int] | None = ref_ground_rgb
    elif dynamic_ground == "enable":
        ground_rgb = compute_ground_rgb(ref_ground_rgb, hour, sky_model=sky_model)
    elif dynamic_ground == "disable":
        ground_rgb = ref_ground_rgb
    else:
        ground_rgb = None

    ground_grad_rgb = (
        compute_ground_gradient_rgb(ground_rgb, hour)
        if ground_rgb is not None
        else None
    )

    return {
        "preset": preset_key,
        "sky_model": sky_model,
        "hour": hour,
        "hour_hhmm": format_hour_hhmm(hour),
        "kelvin": kelvin,
        "sky_type": sky_type,
        "dynamic_sky": dynamic_sky,
        "custom_sky_enabled": custom_sky_enabled,
        "dynamic_ground": dynamic_ground,
        "sky_rgb": sky_rgb,
        "horizon_rgb": horizon_rgb,
        "ground_rgb": ground_rgb,
        "ground_grad_rgb": ground_grad_rgb,
        "update_style": update_style,
    }


def apply_sky_to_ingetrazo(
    app: Any,
    sky_type: str,
    dynamic_sky: str,
    dynamic_ground: str,
    sky_rgb: tuple[int, int, int],
    horizon_rgb: tuple[int, int, int],
    ground_rgb: tuple[int, int, int] | None,
    update_style: bool,
    custom_sky_enabled: bool = False,
) -> tuple[bool, list[str]]:
    """Applies sky and ground settings to effective Style and triggers Viewport redraw."""
    notes: list[str] = []
    applied_any = False

    win = _get_main_window(app)
    vp = getattr(win, "viewport", None) if win is not None else None
    if vp is None:
        return False, ["Viewport not found on open_window.viewport"]

    eff_fn = getattr(vp, "_effective_style", None)
    style = None
    if callable(eff_fn):
        try:
            style = eff_fn()
        except Exception as exc:
            notes.append(f"Failed to read _effective_style(): {exc}")

    if style is None:
        return False, ["Effective style not available on viewport._effective_style()"]

    sky_01 = rgb255_to_01(sky_rgb)
    style_horizon_01 = rgb255_to_01(horizon_rgb) if sky_type == "gradient" else None

    if sky_type == "none":
        try:
            style.sky = False
            style.sky_color = DEFAULT_SKY_01
            style.horizon_color = None
            notes.append(
                f"EffectiveStyle.sky=False, sky_color={DEFAULT_SKY_01}, horizon_color=None"
            )
            applied_any = True
        except Exception as exc:
            notes.append(f"Failed to clear EffectiveStyle sky: {exc}")
    elif custom_sky_enabled:
        try:
            style.sky = True
            style.sky_color = sky_01
            notes.append(f"EffectiveStyle.sky=True (custom), sky_color={sky_01}")
            applied_any = True
        except Exception as exc:
            notes.append(f"Failed custom EffectiveStyle.sky_color: {exc}")

        try:
            style.horizon_color = style_horizon_01
            notes.append(f"EffectiveStyle.horizon_color={style_horizon_01}")
            applied_any = True
        except Exception as exc:
            notes.append(f"Failed custom EffectiveStyle.horizon_color: {exc}")
    elif dynamic_sky == "disable":
        try:
            style.sky = True
            style.sky_color = DEFAULT_SKY_01
            style.horizon_color = None
            notes.append(
                f"EffectiveStyle.sky=True (static), sky_color={DEFAULT_SKY_01}, horizon_color=None"
            )
            applied_any = True
        except Exception as exc:
            notes.append(f"Failed static EffectiveStyle sky: {exc}")
    else:
        try:
            style.sky = True
            style.sky_color = sky_01
            notes.append(f"EffectiveStyle.sky=True, sky_color={sky_01}")
            applied_any = True
        except Exception as exc:
            notes.append(f"Failed EffectiveStyle.sky_color: {exc}")

        try:
            style.horizon_color = style_horizon_01
            notes.append(f"EffectiveStyle.horizon_color={style_horizon_01}")
            applied_any = True
        except Exception as exc:
            notes.append(f"Failed EffectiveStyle.horizon_color: {exc}")

    if ground_rgb is not None and dynamic_ground != "none":
        gnd_01 = rgb255_to_01(ground_rgb)
        try:
            style.ground = True
            style.ground_color = gnd_01
            notes.append(f"EffectiveStyle.ground=True, ground_color={gnd_01}")
            applied_any = True
        except Exception as exc:
            notes.append(f"Failed EffectiveStyle.ground_color: {exc}")
    elif dynamic_ground == "none":
        try:
            style.ground = None
            style.ground_color = DEFAULT_GROUND_01
            notes.append(
                f"EffectiveStyle.ground=None, ground_color={DEFAULT_GROUND_01}"
            )
            applied_any = True
        except Exception as exc:
            notes.append(f"Failed to clear EffectiveStyle ground: {exc}")

    scene = getattr(vp, "scene", None)
    if update_style and scene is not None and hasattr(scene, "version"):
        try:
            scene.version += 1
            notes.append(f"scene.version -> {scene.version}")
        except Exception as exc:
            notes.append(f"Failed to increment scene.version: {exc}")

    notify_fn = getattr(vp, "notify_scene_changed", None)
    if callable(notify_fn):
        try:
            notify_fn()
            notes.append("viewport.notify_scene_changed()")
        except Exception as exc:
            notes.append(f"Failed viewport.notify_scene_changed(): {exc}")

    update_fn = getattr(vp, "update", None)
    if callable(update_fn):
        try:
            update_fn()
            notes.append("viewport.update()")
            applied_any = True
        except Exception as exc:
            notes.append(f"Failed viewport.update(): {exc}")

    return applied_any, notes