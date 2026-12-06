# SPDX-License-Identifier: GPL-3.0-or-later
"""Dynamic Sky — main tool."""

from __future__ import annotations

from PySide6.QtWidgets import QMessageBox, QWidget
from _dynamic_sky_core import tr
from _dynamic_sky_core.sky_adapter import (
    resolve_sky_state,
    read_shadow_time,
    apply_sky_to_ingetrazo,
)


def _find_panel(app):
    win = getattr(app, "open_window", None) or getattr(app, "window", None)
    if win is None:
        return None
    for w in win.findChildren(QWidget):
        if w.objectName() == "DynamicSkyPanel":
            return w
    return None


def run(app, params: dict | None = None):
    params = dict(params or {})
    panel = _find_panel(app)

    if not params and panel is not None and hasattr(panel, "parametros"):
        params = dict(panel.parametros())

    try:
        if panel is not None and hasattr(panel, "set_progress"):
            panel.set_progress(50, 100)

        if params.get("preset", "custom") == "custom" and params.get("sync_shadows", True):
            shadows_hour = read_shadow_time(app)
            if shadows_hour is not None:
                params["hour"] = shadows_hour

        state = resolve_sky_state(params, app=app)
        applied, notes = apply_sky_to_ingetrazo(
            app=app,
            sky_type=state["sky_type"],
            dynamic_sky=state["dynamic_sky"],
            dynamic_ground=state["dynamic_ground"],
            sky_rgb=state["sky_rgb"],
            horizon_rgb=state["horizon_rgb"],
            ground_rgb=state["ground_rgb"],
            update_style=bool(state.get("update_style", False)),
            custom_sky_enabled=bool(state.get("custom_sky_enabled", False)),
        )

        summary = (
            f"Time={state['hour_hhmm']} | {state['kelvin']:.0f}K | "
            f"Sky={state['sky_rgb']} | Horizon={state['horizon_rgb']}"
        )
        if state["ground_rgb"] is not None:
            summary += f" | Ground={state['ground_rgb']}"

        if panel is not None:
            if applied:
                panel.log_ok(summary)
                for n in notes:
                    panel.log_info(f"Applied: {n}")
            else:
                panel.log_warn(
                    summary
                    + " — Could not apply to effective style on viewport."
                )
            panel.set_progress(100, 100)
        else:
            QMessageBox.information(
                getattr(app, "open_window", None) or getattr(app, "window", None),
                tr("Dynamic Sky"),
                summary,
            )
    except Exception as exc:
        if panel is not None and hasattr(panel, "reset_progress"):
            panel.reset_progress()
            panel.log_error(tr("Error: {e}").format(e=exc))
        else:
            QMessageBox.critical(
                getattr(app, "open_window", None) or getattr(app, "window", None),
                tr("Dynamic Sky"),
                tr("Error: {e}").format(e=exc),
            )