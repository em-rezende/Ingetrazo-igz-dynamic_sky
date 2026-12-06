# SPDX-License-Identifier: GPL-3.0-or-later
"""Dynamic Sky — side panel (QWidget)."""

from __future__ import annotations

import datetime as _dt

from PySide6.QtCore import Qt, Signal, QSettings
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QPushButton, QToolButton, QRadioButton, QButtonGroup,
    QDoubleSpinBox, QCheckBox, QTextEdit,
    QSizePolicy, QFrame, QScrollArea, QColorDialog, QLabel,
    QComboBox,
)

from _dynamic_sky_core import tr, load_icon
from _dynamic_sky_core.sky_adapter import (
    DEFAULT_SKY_01,
    SKY_PRESETS,
    clamp,
    format_hour_hhmm,
    resolve_sky_state,
)

_SETTINGS_PREFIX = "plugins/dynamic_sky/dynamic_sky"
_DEFAULT_CUSTOM_SKY_RGB: tuple[int, int, int] = (74, 135, 217)
_DEFAULT_CUSTOM_HORIZON_RGB: tuple[int, int, int] = (189, 217, 247)


class _CollapsibleSection(QWidget):
    def __init__(self, title: str, parent=None, expanded: bool = True):
        super().__init__(parent)
        self._expanded = expanded
        self.setMinimumWidth(0)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)

        self._toggle = QToolButton(self)
        self._toggle.setCheckable(True)
        self._toggle.setChecked(expanded)
        self._toggle.setArrowType(
            Qt.DownArrow if expanded else Qt.RightArrow)
        self._toggle.setAutoRaise(True)
        self._toggle.setText(title)
        self._toggle.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self._toggle.setMinimumWidth(0)
        self._toggle.setSizePolicy(
            QSizePolicy.Ignored, QSizePolicy.Fixed)
        self._toggle.clicked.connect(self._on_toggle)

        self._body = QWidget(self)
        self._body.setMinimumWidth(0)
        self._body.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self._body_layout = QVBoxLayout(self._body)
        self._body_layout.setContentsMargins(4, 4, 4, 4)
        self._body_layout.setSpacing(4)
        self._body.setVisible(expanded)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(self._toggle)
        outer.addWidget(self._body)

    def _on_toggle(self, checked: bool):
        self._expanded = checked
        self._body.setVisible(checked)
        self._toggle.setArrowType(
            Qt.DownArrow if checked else Qt.RightArrow)
        self._body.updateGeometry()
        self.updateGeometry()

    def body_layout(self) -> QVBoxLayout:
        return self._body_layout

    def is_expanded(self) -> bool:
        return self._expanded


class _TimeSpinBox(QDoubleSpinBox):
    """Time spinbox showing and parsing hh:mm with ':' separator."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setRange(0.0, 23.99)
        self.setSingleStep(0.5)
        self.setDecimals(2)
        self.setValue(7.0)

    def textFromValue(self, value: float) -> str:  # noqa: N802
        return format_hour_hhmm(value)

    def valueFromText(self, text: str) -> float:  # noqa: N802
        cleaned = (text or "").strip()
        if ":" in cleaned:
            parts = cleaned.split(":", 1)
            try:
                h = int(parts[0])
                m = int(parts[1])
                if 0 <= h <= 23 and 0 <= m <= 59:
                    return clamp(h + m / 60.0, 0.0, 23.99)
            except ValueError:
                pass
        try:
            return clamp(float(cleaned.replace(",", ".")), 0.0, 23.99)
        except ValueError:
            return self.value()


class _ColorSwatchButton(QPushButton):
    """Clickable color picker swatch."""

    color_changed = Signal(tuple)

    def __init__(self, rgb: tuple[int, int, int], title: str, parent=None):
        super().__init__(parent)
        self._rgb = (int(rgb[0]), int(rgb[1]), int(rgb[2]))
        self._dialog_title = title
        self.setFixedSize(36, 22)
        self.setCursor(Qt.PointingHandCursor)
        self._refresh_style()
        self.clicked.connect(self._pick_color)

    def rgb(self) -> tuple[int, int, int]:
        return self._rgb

    def set_rgb(self, rgb: tuple[int, int, int]):
        self._rgb = (int(rgb[0]), int(rgb[1]), int(rgb[2]))
        self._refresh_style()

    def _refresh_style(self):
        r, g, b = self._rgb
        self.setToolTip(f"RGB ({r}, {g}, {b})")
        self.setStyleSheet(
            f"QPushButton {{ background-color: rgb({r}, {g}, {b}); "
            f"border: 1px solid #666; border-radius: 3px; }}"
            f"QPushButton:hover {{ border: 1px solid #aaa; }}"
        )

    def _pick_color(self):
        r, g, b = self._rgb
        chosen = QColorDialog.getColor(
            QColor(r, g, b), self.window() or self, self._dialog_title
        )
        if chosen.isValid():
            self._rgb = (chosen.red(), chosen.green(), chosen.blue())
            self._refresh_style()
            self.color_changed.emit(self._rgb)


class _SkyPreviewWidget(QWidget):
    """Sky color preview area showing gradient, solid color, or disabled/none state."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._sky_rgb = (74, 134, 218)
        self._horizon_rgb = (188, 218, 248)
        self._mode = "gradient"
        self._caption = ""
        self._ground_rgb: tuple[int, int, int] | None = None
        self._ground_grad_rgb: tuple[int, int, int] | None = None
        self._ground_gradient = False
        self.setMinimumHeight(84)
        self.setMaximumHeight(100)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def set_preview(
        self,
        sky_rgb: tuple[int, int, int],
        horizon_rgb: tuple[int, int, int],
        mode: str,
        caption: str = "",
        ground_rgb: tuple[int, int, int] | None = None,
        ground_grad_rgb: tuple[int, int, int] | None = None,
        ground_gradient: bool = False,
    ):
        self._sky_rgb = sky_rgb
        self._horizon_rgb = horizon_rgb
        self._mode = mode
        self._caption = caption
        self._ground_rgb = ground_rgb
        self._ground_grad_rgb = ground_grad_rgb
        self._ground_gradient = ground_gradient
        self.update()

    def paintEvent(self, event):  # noqa: N802
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        rect = self.rect().adjusted(1, 1, -1, -1)
        sky_q = QColor(*self._sky_rgb)
        hor_q = QColor(*self._horizon_rgb)

        if self._mode == "none":
            painter.fillRect(rect, QColor(42, 45, 50))
        elif self._mode == "gradient":
            grad = QLinearGradient(0, rect.top(), 0, rect.bottom())
            grad.setColorAt(0.0, sky_q)
            grad.setColorAt(1.0, hor_q)
            painter.fillRect(rect, grad)
        else:
            painter.fillRect(rect, sky_q)

        if self._ground_rgb is not None:
            gnd_h = max(12, int(rect.height() * 0.28))
            gnd_rect = rect.adjusted(0, rect.height() - gnd_h, 0, 0)
            gnd_q = QColor(*self._ground_rgb)
            if self._ground_gradient and self._ground_grad_rgb is not None:
                gnd_grad = QLinearGradient(0, gnd_rect.top(), 0, gnd_rect.bottom())
                gnd_grad.setColorAt(0.0, QColor(*self._ground_grad_rgb))
                gnd_grad.setColorAt(1.0, gnd_q)
                painter.fillRect(gnd_rect, gnd_grad)
            else:
                painter.fillRect(gnd_rect, gnd_q)

        painter.setPen(QPen(QColor(90, 90, 90), 1))
        painter.drawRoundedRect(rect, 4, 4)

        if self._caption:
            painter.setPen(QColor(255, 255, 255))
            painter.drawText(
                rect.adjusted(8, 4, -8, -4),
                Qt.AlignBottom | Qt.AlignLeft,
                self._caption,
            )
        painter.end()


class MeuPluginPanel(QWidget):
    """Dynamic Sky side panel."""

    executar_requisitado = Signal(dict)

    def __init__(self, app, parent=None):
        super().__init__(parent)
        self._app = app
        self._window = parent
        self._settings = QSettings()
        self._syncing_preset = False

        self.setObjectName("DynamicSkyPanel")
        self.setWindowTitle(tr("Dynamic Sky"))
        self.setMinimumWidth(210)
        self.setMinimumHeight(140)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)

        self._build_ui()
        self._wire_signals()
        self._restore_state()
        self._refresh_preview()

        self.log_info(tr("Dynamic Sky panel ready."))

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.scroll_area.setMinimumWidth(0)
        self.scroll_area.setMinimumHeight(100)
        self.scroll_area.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        outer.addWidget(self.scroll_area)

        content = QWidget(self.scroll_area)
        content.setMinimumWidth(0)
        self.scroll_area.setWidget(content)

        root = QVBoxLayout(content)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        sec_params = _CollapsibleSection(tr("Dynamic Sky Settings"), content)
        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignRight)
        form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        form.setContentsMargins(4, 4, 4, 4)
        form.setSpacing(6)

        self.cb_preset = QComboBox(content)
        for key, item in SKY_PRESETS.items():
            self.cb_preset.addItem(tr(item["label"]), key)
        form.addRow(tr("Preset:"), self.cb_preset)

        sky_type_row = QHBoxLayout()
        self.rb_solid = QRadioButton(tr("Solid"), content)
        self.rb_gradient = QRadioButton(tr("Gradient"), content)
        self.rb_sky_type_none = QRadioButton(tr("None"), content)
        self.rb_gradient.setChecked(True)
        self._sky_type_group = QButtonGroup(self)
        self._sky_type_group.addButton(self.rb_solid)
        self._sky_type_group.addButton(self.rb_gradient)
        self._sky_type_group.addButton(self.rb_sky_type_none)
        sky_type_row.addWidget(self.rb_solid)
        sky_type_row.addWidget(self.rb_gradient)
        sky_type_row.addWidget(self.rb_sky_type_none)
        form.addRow(tr("Sky type:"), sky_type_row)

        dyn_sky_row = QHBoxLayout()
        self.rb_sky_enable = QRadioButton(tr("Enable"), content)
        self.rb_sky_disable = QRadioButton(tr("Disable"), content)
        self.rb_sky_enable.setChecked(True)
        self._dyn_sky_group = QButtonGroup(self)
        self._dyn_sky_group.addButton(self.rb_sky_enable)
        self._dyn_sky_group.addButton(self.rb_sky_disable)
        dyn_sky_row.addWidget(self.rb_sky_enable)
        dyn_sky_row.addWidget(self.rb_sky_disable)
        form.addRow(tr("Dynamic sky:"), dyn_sky_row)

        self.ck_custom_sky = QCheckBox(
            tr("Use custom sky gradient colors"), content
        )
        self.ck_custom_sky.setChecked(False)
        form.addRow(tr("Custom sky:"), self.ck_custom_sky)

        custom_sky_row = QHBoxLayout()
        custom_sky_row.setSpacing(6)
        self.swatch_sky_top = _ColorSwatchButton(
            _DEFAULT_CUSTOM_SKY_RGB, tr("Custom Sky Top Color"), content
        )
        self.swatch_sky_horizon = _ColorSwatchButton(
            _DEFAULT_CUSTOM_HORIZON_RGB, tr("Custom Sky Horizon Color"), content
        )
        custom_sky_row.addWidget(QLabel(tr("Top:"), content))
        custom_sky_row.addWidget(self.swatch_sky_top)
        custom_sky_row.addWidget(QLabel(tr("Horizon:"), content))
        custom_sky_row.addWidget(self.swatch_sky_horizon)
        custom_sky_row.addStretch(1)
        form.addRow("", custom_sky_row)

        dyn_gnd_row = QHBoxLayout()
        self.rb_gnd_enable = QRadioButton(tr("Enable"), content)
        self.rb_gnd_disable = QRadioButton(tr("Disable"), content)
        self.rb_gnd_none = QRadioButton(tr("None"), content)
        self.rb_gnd_none.setChecked(True)
        self._dyn_gnd_group = QButtonGroup(self)
        self._dyn_gnd_group.addButton(self.rb_gnd_enable)
        self._dyn_gnd_group.addButton(self.rb_gnd_disable)
        self._dyn_gnd_group.addButton(self.rb_gnd_none)
        dyn_gnd_row.addWidget(self.rb_gnd_enable)
        dyn_gnd_row.addWidget(self.rb_gnd_disable)
        dyn_gnd_row.addWidget(self.rb_gnd_none)
        form.addRow(tr("Dynamic ground:"), dyn_gnd_row)

        gnd_col_row = QHBoxLayout()
        gnd_col_row.setSpacing(6)
        self.swatch_ground = _ColorSwatchButton(
            (68, 92, 58), tr("Reference Ground Color"), content
        )
        self.btn_apply_ground = QPushButton(tr("Apply"), content)
        gnd_col_row.addWidget(self.swatch_ground)
        gnd_col_row.addWidget(self.btn_apply_ground)
        gnd_col_row.addStretch(1)
        form.addRow(tr("Reference ground:"), gnd_col_row)

        upd_style_row = QHBoxLayout()
        self.rb_upd_enable = QRadioButton(tr("Enable"), content)
        self.rb_upd_disable = QRadioButton(tr("Disable"), content)
        self.rb_upd_disable.setChecked(True)
        self._upd_style_group = QButtonGroup(self)
        self._upd_style_group.addButton(self.rb_upd_enable)
        self._upd_style_group.addButton(self.rb_upd_disable)
        upd_style_row.addWidget(self.rb_upd_enable)
        upd_style_row.addWidget(self.rb_upd_disable)
        form.addRow(tr("Update style:"), upd_style_row)

        self.sp_hour = _TimeSpinBox(content)
        self.sp_hour.setValue(7.0)
        form.addRow(tr("Time of day:"), self.sp_hour)

        self.ck_sync_shadows = QCheckBox(
            tr("Read time from Shadows when available"), content)
        self.ck_sync_shadows.setChecked(True)
        form.addRow("", self.ck_sync_shadows)

        sec_params.body_layout().addLayout(form)

        lbl_prev = QLabel(tr("Sky preview:"), content)
        self.sky_preview = _SkyPreviewWidget(content)
        sec_params.body_layout().addWidget(lbl_prev)
        sec_params.body_layout().addWidget(self.sky_preview)

        root.addWidget(sec_params)

        sec_actions = _CollapsibleSection(tr("Actions"), content)
        row_actions = QHBoxLayout()
        row_actions.setSpacing(6)

        self.btn_executar = QPushButton(
            load_icon("icon_run", self._window), tr("Apply"), content)
        self.btn_executar.setDefault(True)
        self.btn_executar.setSizePolicy(
            QSizePolicy.MinimumExpanding, QSizePolicy.Fixed)
        row_actions.addWidget(self.btn_executar)

        self.btn_limpar = QPushButton(tr("Reset"), content)
        self.btn_limpar.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        row_actions.addWidget(self.btn_limpar)

        self.btn_cancelar = QPushButton(tr("Cancel"), content)
        self.btn_cancelar.setEnabled(False)
        self.btn_cancelar.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        row_actions.addWidget(self.btn_cancelar)

        sec_actions.body_layout().addLayout(row_actions)
        root.addWidget(sec_actions)

        sec_log = _CollapsibleSection(tr("Log"), content, expanded=False)
        self.txt_log = QTextEdit(content)
        self.txt_log.setReadOnly(True)
        self.txt_log.setPlaceholderText(
            tr("Sky calculation and host diagnostics will appear here."))
        self.txt_log.setMinimumHeight(48)
        self.txt_log.setMaximumHeight(72)
        self.txt_log.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        sec_log.body_layout().addWidget(self.txt_log)

        row_log = QHBoxLayout()
        row_log.addStretch(1)
        self.btn_limpar_log = QPushButton(tr("Clear log"), content)
        row_log.addWidget(self.btn_limpar_log)
        sec_log.body_layout().addLayout(row_log)

        root.addWidget(sec_log)
        root.addStretch(1)

        self._sections = {
            "params": sec_params,
            "actions": sec_actions,
            "log": sec_log,
        }

    def _wire_signals(self):
        self.btn_executar.clicked.connect(self._on_executar)
        self.btn_apply_ground.clicked.connect(self._on_apply_ground)
        self.btn_limpar.clicked.connect(self._on_limpar)
        self.btn_limpar_log.clicked.connect(self.txt_log.clear)
        self.btn_cancelar.clicked.connect(self._on_cancelar)

        self.cb_preset.currentIndexChanged.connect(self._on_preset_changed)
        self.ck_custom_sky.toggled.connect(self._on_custom_sky_changed)
        self.swatch_sky_top.color_changed.connect(self._on_custom_sky_color_changed)
        self.swatch_sky_horizon.color_changed.connect(self._on_custom_sky_color_changed)
        self.swatch_ground.color_changed.connect(self._on_ground_color_changed)

        for btn in (
            self.rb_solid, self.rb_gradient, self.rb_sky_type_none,
            self.rb_sky_enable, self.rb_sky_disable,
            self.rb_gnd_enable, self.rb_gnd_disable, self.rb_gnd_none,
            self.rb_upd_enable, self.rb_upd_disable,
        ):
            btn.toggled.connect(self._on_setting_changed)

        self.sp_hour.valueChanged.connect(self._on_hour_changed)
        self.ck_sync_shadows.toggled.connect(self._on_setting_changed)

        for sec in self._sections.values():
            sec._toggle.clicked.connect(lambda _c=False: self._save_state())

    def _current_sky_type(self) -> str:
        if self.rb_solid.isChecked():
            return "solid"
        if self.rb_sky_type_none.isChecked():
            return "none"
        return "gradient"

    def _current_dynamic_sky(self) -> str:
        if self.rb_sky_disable.isChecked():
            return "disable"
        return "enable"

    def _current_dynamic_ground(self) -> str:
        if self.rb_gnd_enable.isChecked():
            return "enable"
        if self.rb_gnd_disable.isChecked():
            return "disable"
        return "none"

    def _on_preset_changed(self, _idx: int):
        if self._syncing_preset:
            return
        key = str(self.cb_preset.currentData() or "custom")
        preset = SKY_PRESETS.get(key)
        if preset and key != "custom":
            self._syncing_preset = True
            try:
                if preset.get("hour") is not None:
                    self.sp_hour.setValue(float(preset["hour"]))
                ptype = preset.get("sky_type")
                if ptype == "solid":
                    self.rb_solid.setChecked(True)
                elif ptype == "gradient":
                    self.rb_gradient.setChecked(True)
                elif ptype == "none":
                    self.rb_sky_type_none.setChecked(True)
            finally:
                self._syncing_preset = False
        self._refresh_preview()
        self._save_state()

    def _on_hour_changed(self, _val: float):
        if not self._syncing_preset:
            if self.cb_preset.currentData() != "custom":
                self._syncing_preset = True
                try:
                    idx = self.cb_preset.findData("custom")
                    if idx >= 0:
                        self.cb_preset.setCurrentIndex(idx)
                finally:
                    self._syncing_preset = False
            self._refresh_preview()
            self._save_state()

    def _on_setting_changed(self, _checked: bool = False):
        self._refresh_preview()
        self._save_state()

    def _on_custom_sky_changed(self, _checked: bool = False):
        self._refresh_preview()
        self._save_state()

    def _on_custom_sky_color_changed(self, _rgb: tuple[int, int, int]):
        self._refresh_preview()
        self._save_state()

    def _on_ground_color_changed(self, rgb: tuple[int, int, int]):
        self._refresh_preview()
        self._save_state()
        self.log_info(
            tr("Reference ground color set to RGB {c}.").format(c=rgb)
        )

    def _on_apply_ground(self):
        params = self.parametros()
        params["force_ground_static"] = True
        self.executar_requisitado.emit(params)

    def _refresh_preview(self):
        params = self.parametros()
        preview_params = dict(params)
        if preview_params["preset"] != "custom":
            preset_cfg = SKY_PRESETS.get(preview_params["preset"], {})
            if preset_cfg.get("sky_model"):
                preview_params["sky_model"] = preset_cfg["sky_model"]
            preview_params["preset"] = "custom"
        state = resolve_sky_state(preview_params)
        sky_type = state.get("sky_type", self._current_sky_type())
        dyn_sky = state.get("dynamic_sky", self._current_dynamic_sky())
        custom_enabled = bool(state.get("custom_sky_enabled", False))

        static_sky_rgb = (
            int(round(DEFAULT_SKY_01[0] * 255.0)),
            int(round(DEFAULT_SKY_01[1] * 255.0)),
            int(round(DEFAULT_SKY_01[2] * 255.0)),
        )

        if sky_type == "none":
            mode = "none"
            label_mode = tr("None")
            sky_rgb = state["sky_rgb"]
            horizon_rgb = state["horizon_rgb"]
        elif custom_enabled:
            sky_rgb = state["sky_rgb"]
            horizon_rgb = (
                state["horizon_rgb"] if sky_type == "gradient" else state["sky_rgb"]
            )
            mode = "gradient" if sky_type == "gradient" else "solid"
            label_mode = tr("Custom")
        elif dyn_sky == "disable":
            mode = "solid"
            label_mode = tr("Static")
            sky_rgb = static_sky_rgb
            horizon_rgb = static_sky_rgb
        elif sky_type == "gradient":
            mode = "gradient"
            label_mode = tr("Gradient")
            sky_rgb = state["sky_rgb"]
            horizon_rgb = state["horizon_rgb"]
        else:
            mode = "solid"
            label_mode = tr("Solid")
            sky_rgb = state["sky_rgb"]
            horizon_rgb = state["horizon_rgb"]

        caption = f"{state['hour_hhmm']}  |  {state['kelvin']:.0f}K  |  {label_mode}"
        self.sky_preview.set_preview(
            sky_rgb=sky_rgb,
            horizon_rgb=horizon_rgb,
            mode=mode,
            caption=caption,
            ground_rgb=state.get("ground_rgb"),
            ground_grad_rgb=state.get("ground_grad_rgb"),
            ground_gradient=(state.get("dynamic_ground") == "enable"),
        )

    def log(self, level: str, message: str):
        colors = {
            "info": "#6aa9ff",
            "ok":   "#3fbf72",
            "warn": "#d9a441",
            "error": "#d9534f",
        }
        stamp = _dt.datetime.now().strftime("%H:%M:%S")
        color = colors.get(level, colors["info"])
        self.txt_log.append(
            f'<span style="color:#888">[{stamp}]</span> '
            f'<span style="color:{color}">[{level}]</span> {message}'
        )

    def log_info(self, msg):  self.log("info", msg)
    def log_ok(self, msg):    self.log("ok", msg)
    def log_warn(self, msg):  self.log("warn", msg)
    def log_error(self, msg): self.log("error", msg)

    def set_progress(self, value: int, total: int = 100):
        if total > 0 and value >= total:
            self.btn_cancelar.setEnabled(False)

    def reset_progress(self):
        self.btn_cancelar.setEnabled(False)

    def parametros(self) -> dict:
        return {
            "preset": str(self.cb_preset.currentData() or "custom"),
            "sky_type": self._current_sky_type(),
            "dynamic_sky": self._current_dynamic_sky(),
            "custom_sky_enabled": self.ck_custom_sky.isChecked(),
            "custom_sky_rgb": self.swatch_sky_top.rgb(),
            "custom_horizon_rgb": self.swatch_sky_horizon.rgb(),
            "dynamic_ground": self._current_dynamic_ground(),
            "reference_ground_rgb": self.swatch_ground.rgb(),
            "update_style": self.rb_upd_enable.isChecked(),
            "hour": float(self.sp_hour.value()),
            "sync_shadows": self.ck_sync_shadows.isChecked(),
            "force_ground_static": False,
        }

    def _on_executar(self):
        params = self.parametros()
        self.btn_cancelar.setEnabled(True)
        self.executar_requisitado.emit(params)

    def _on_limpar(self):
        self._syncing_preset = True
        try:
            idx = self.cb_preset.findData("custom")
            if idx >= 0:
                self.cb_preset.setCurrentIndex(idx)
            self.rb_gradient.setChecked(True)
            self.rb_sky_enable.setChecked(True)
            self.ck_custom_sky.setChecked(False)
            self.swatch_sky_top.set_rgb(_DEFAULT_CUSTOM_SKY_RGB)
            self.swatch_sky_horizon.set_rgb(_DEFAULT_CUSTOM_HORIZON_RGB)
            self.rb_gnd_none.setChecked(True)
            self.rb_upd_disable.setChecked(True)
            self.sp_hour.setValue(7.0)
            self.ck_sync_shadows.setChecked(True)
            self.swatch_ground.set_rgb((68, 92, 58))
        finally:
            self._syncing_preset = False
        self.reset_progress()
        self._refresh_preview()
        self._save_state()
        self.log_info(tr("Settings reset to defaults."))

    def _on_cancelar(self):
        self.reset_progress()
        self.log_warn(tr("Canceled by user."))

    def _restore_state(self):
        s = self._settings
        self._syncing_preset = True
        try:
            preset_key = s.value(f"{_SETTINGS_PREFIX}/preset", "custom", type=str)
            idx = self.cb_preset.findData(preset_key)
            if idx >= 0:
                self.cb_preset.setCurrentIndex(idx)

            sky_type = s.value(f"{_SETTINGS_PREFIX}/sky_type", "gradient", type=str)
            if sky_type == "solid":
                self.rb_solid.setChecked(True)
            elif sky_type == "none":
                self.rb_sky_type_none.setChecked(True)
            else:
                self.rb_gradient.setChecked(True)

            dyn_sky = s.value(f"{_SETTINGS_PREFIX}/dynamic_sky", "enable", type=str)
            if dyn_sky == "disable":
                self.rb_sky_disable.setChecked(True)
            else:
                self.rb_sky_enable.setChecked(True)

            self.ck_custom_sky.setChecked(
                s.value(f"{_SETTINGS_PREFIX}/custom_sky_enabled", False, type=bool))
            top_r = s.value(
                f"{_SETTINGS_PREFIX}/custom_sky_r", _DEFAULT_CUSTOM_SKY_RGB[0], type=int)
            top_g = s.value(
                f"{_SETTINGS_PREFIX}/custom_sky_g", _DEFAULT_CUSTOM_SKY_RGB[1], type=int)
            top_b = s.value(
                f"{_SETTINGS_PREFIX}/custom_sky_b", _DEFAULT_CUSTOM_SKY_RGB[2], type=int)
            self.swatch_sky_top.set_rgb((top_r, top_g, top_b))

            hor_r = s.value(
                f"{_SETTINGS_PREFIX}/custom_hor_r", _DEFAULT_CUSTOM_HORIZON_RGB[0], type=int)
            hor_g = s.value(
                f"{_SETTINGS_PREFIX}/custom_hor_g", _DEFAULT_CUSTOM_HORIZON_RGB[1], type=int)
            hor_b = s.value(
                f"{_SETTINGS_PREFIX}/custom_hor_b", _DEFAULT_CUSTOM_HORIZON_RGB[2], type=int)
            self.swatch_sky_horizon.set_rgb((hor_r, hor_g, hor_b))

            dyn_gnd = s.value(f"{_SETTINGS_PREFIX}/dynamic_ground", "none", type=str)
            if dyn_gnd == "enable":
                self.rb_gnd_enable.setChecked(True)
            elif dyn_gnd == "disable":
                self.rb_gnd_disable.setChecked(True)
            else:
                self.rb_gnd_none.setChecked(True)

            self.rb_upd_enable.setChecked(
                s.value(f"{_SETTINGS_PREFIX}/update_style", False, type=bool))
            h_val = s.value(f"{_SETTINGS_PREFIX}/hour", 7.0, type=float)
            self.sp_hour.setValue(h_val)
            self.ck_sync_shadows.setChecked(
                s.value(f"{_SETTINGS_PREFIX}/sync_shadows", True, type=bool))

            r = s.value(f"{_SETTINGS_PREFIX}/ref_gnd_r", 68, type=int)
            g = s.value(f"{_SETTINGS_PREFIX}/ref_gnd_g", 92, type=int)
            b = s.value(f"{_SETTINGS_PREFIX}/ref_gnd_b", 58, type=int)
            self.swatch_ground.set_rgb((r, g, b))
        finally:
            self._syncing_preset = False

        for key, sec in self._sections.items():
            expanded = s.value(
                f"{_SETTINGS_PREFIX}/sec_{key}_expanded", True, type=bool)
            if expanded != sec.is_expanded():
                sec._toggle.setChecked(expanded)
                sec._on_toggle(expanded)

    def _save_state(self):
        s = self._settings
        s.setValue(
            f"{_SETTINGS_PREFIX}/preset",
            str(self.cb_preset.currentData() or "custom"),
        )
        s.setValue(f"{_SETTINGS_PREFIX}/sky_type", self._current_sky_type())
        s.setValue(f"{_SETTINGS_PREFIX}/dynamic_sky", self._current_dynamic_sky())
        s.setValue(
            f"{_SETTINGS_PREFIX}/custom_sky_enabled", self.ck_custom_sky.isChecked())

        top_r, top_g, top_b = self.swatch_sky_top.rgb()
        s.setValue(f"{_SETTINGS_PREFIX}/custom_sky_r", top_r)
        s.setValue(f"{_SETTINGS_PREFIX}/custom_sky_g", top_g)
        s.setValue(f"{_SETTINGS_PREFIX}/custom_sky_b", top_b)

        hor_r, hor_g, hor_b = self.swatch_sky_horizon.rgb()
        s.setValue(f"{_SETTINGS_PREFIX}/custom_hor_r", hor_r)
        s.setValue(f"{_SETTINGS_PREFIX}/custom_hor_g", hor_g)
        s.setValue(f"{_SETTINGS_PREFIX}/custom_hor_b", hor_b)

        s.setValue(f"{_SETTINGS_PREFIX}/dynamic_ground", self._current_dynamic_ground())
        s.setValue(f"{_SETTINGS_PREFIX}/update_style", self.rb_upd_enable.isChecked())
        s.setValue(f"{_SETTINGS_PREFIX}/hour", float(self.sp_hour.value()))
        s.setValue(f"{_SETTINGS_PREFIX}/sync_shadows", self.ck_sync_shadows.isChecked())

        r, g, b = self.swatch_ground.rgb()
        s.setValue(f"{_SETTINGS_PREFIX}/ref_gnd_r", r)
        s.setValue(f"{_SETTINGS_PREFIX}/ref_gnd_g", g)
        s.setValue(f"{_SETTINGS_PREFIX}/ref_gnd_b", b)

        for key, sec in self._sections.items():
            s.setValue(f"{_SETTINGS_PREFIX}/sec_{key}_expanded", sec.is_expanded())


def make_panel(app, window):
    """Returns the panel content QWidget for app.add_panel."""
    return MeuPluginPanel(app, window)