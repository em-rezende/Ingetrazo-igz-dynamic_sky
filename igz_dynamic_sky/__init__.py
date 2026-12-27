# SPDX-License-Identifier: GPL-3.0-or-later
"""Dynamic Sky — ponto de entrada no IngeTrazo."""

from __future__ import annotations

import importlib.util
import os
import sys
import traceback
import types

from PySide6.QtCore import Qt, QEvent, QSettings, QTimer
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMessageBox, QToolBar, QTabBar

_HERE = os.path.dirname(os.path.abspath(__file__))

KEY = "dynamic_sky"
TITLE = "Dynamic Sky"
VERSION = "1.0.1"

TOOLBAR_OBJECT_NAME = f"{KEY}_toolbar"

SETTINGS_KEY_POS = f"plugins/{KEY}/toolbar_pos"
SETTINGS_KEY_VISIBLE = f"plugins/{KEY}/toolbar_visible"
SETTINGS_KEY_PLACED = f"plugins/{KEY}/toolbar_placed"


def _load_package(pkg_name, folder):
    if pkg_name in sys.modules:
        return sys.modules[pkg_name]

    stub = types.ModuleType(pkg_name)
    stub.__path__ = [os.path.join(_HERE, folder)]
    sys.modules[pkg_name] = stub

    init_path = os.path.join(_HERE, folder, "__init__.py")
    if os.path.isfile(init_path):
        spec = importlib.util.spec_from_file_location(pkg_name, init_path)
        pkg = importlib.util.module_from_spec(spec)
        pkg.__path__ = stub.__path__
        sys.modules[pkg_name] = pkg
        spec.loader.exec_module(pkg)
        return pkg

    return stub


_load_package("_dynamic_sky_core", "core")
_load_package("_dynamic_sky_tools", "tools")

from _dynamic_sky_core import (           # noqa: E402
    apply_icon_size,
    load_icon,
    tr,
)
from _dynamic_sky_core.panel import make_panel       # noqa: E402
from _dynamic_sky_tools import ALL as TOOLS          # noqa: E402


COMMANDS = [
    {
        "spec": {
            "name": "Apply Dynamic Sky",
            "icon": "dynamic_sky",
            "tip": "Update sky and ground colors based on time of day.",
        },
        "tool": "dynamic_sky",
    },
]


def _make_theme_watch_class():
    from PySide6.QtCore import QObject

    class _ThemeWatch(QObject):
        def __init__(self, actions, refresh):
            super().__init__()
            self._actions = actions
            self._refresh = refresh

        def eventFilter(self, obj, event):  # noqa: N802
            if event.type() in (
                QEvent.PaletteChange,
                QEvent.ApplicationPaletteChange,
                QEvent.StyleChange,
            ):
                try:
                    self._refresh(self._actions)
                except Exception:
                    pass
            return False

    return _ThemeWatch


def _refresh_icons(window, actions):
    for action, icon_name in actions:
        try:
            action.setIcon(load_icon(icon_name, window))
        except Exception:
            pass


def _area_name(area):
    if area == Qt.LeftToolBarArea:
        return "left"
    if area == Qt.RightToolBarArea:
        return "right"
    if area == Qt.BottomToolBarArea:
        return "bottom"
    return "top"


def _area_from_name(name):
    return {
        "left": Qt.LeftToolBarArea,
        "right": Qt.RightToolBarArea,
        "bottom": Qt.BottomToolBarArea,
    }.get(name, Qt.TopToolBarArea)


def _install_position_saver(window, toolbar, settings):
    from PySide6.QtCore import QObject

    class _PositionSaver(QObject):
        def __init__(self):
            super().__init__(toolbar)
            self._prev_area = window.toolBarArea(toolbar)
            self._prev_visible = toolbar.isVisible()

        def eventFilter(self, obj, event):  # noqa: N802
            try:
                if event.type() == QEvent.Move:
                    area = window.toolBarArea(toolbar)
                    if area != self._prev_area:
                        self._prev_area = area
                        settings.setValue(SETTINGS_KEY_POS, _area_name(area))
                elif event.type() == QEvent.Hide:
                    if self._prev_visible:
                        self._prev_visible = False
                        settings.setValue(SETTINGS_KEY_VISIBLE, False)
                elif event.type() == QEvent.Show:
                    if not self._prev_visible:
                        self._prev_visible = True
                        settings.setValue(SETTINGS_KEY_VISIBLE, True)
            except Exception:
                pass
            return False

    saver = _PositionSaver()
    toolbar.installEventFilter(saver)
    toolbar._dynamic_sky_saver = saver


def _force_toolbar_visible(window, toolbar):
    """Força a toolbar ao topo e reempacota se o IngeTrazo a tiver empurrado
    para fora da janela (pos x/y fora do retângulo).
    """
    try:
        add_toolbar = getattr(window, "addToolBar", None)
        if callable(add_toolbar):
            add_toolbar(Qt.TopToolBarArea, toolbar)
        toolbar.setVisible(True)
        toolbar.show()
        toolbar.raise_()
    except Exception:
        traceback.print_exc()
    for name in ("_pack_toolbars", "_wrap_toolbar_rows", "_place_new_toolbars"):
        fn = getattr(window, name, None)
        if callable(fn):
            try:
                fn()
            except Exception:
                pass


def _place_toolbar(window, toolbar):
    """Adiciona a toolbar ao topo, limpando a posição salva.

    O IngeTrazo guarda a posição em ``plugins/dynamic_sky/toolbar_pos`` e às
    vezes re-empacota toolbars em coordenadas fora da janela. Limpar a
    posição + re-adicionar ao topo + reempacotar evita esse bug.
    """
    try:
        st = QSettings()
        st.remove(SETTINGS_KEY_POS)
        st.setValue(SETTINGS_KEY_VISIBLE, True)
        st.setValue(SETTINGS_KEY_PLACED, True)
    except Exception:
        pass

    try:
        add_toolbar = getattr(window, "addToolBar", None)
        if callable(add_toolbar):
            add_toolbar(Qt.TopToolBarArea, toolbar)
        toolbar.setVisible(True)
        toolbar.show()
        toolbar.raise_()
    except Exception:
        traceback.print_exc()

    QTimer.singleShot(0, lambda: _force_toolbar_visible(window, toolbar))
    QTimer.singleShot(250, lambda: _force_toolbar_visible(window, toolbar))

    try:
        _install_position_saver(window, toolbar, QSettings())
    except Exception:
        pass


_PANEL_DOCK = None


def _bring_dock_to_front(window, dock):
    if dock is None:
        return
    try:
        siblings = dock.tabifiedDockWidgets()
    except Exception:
        siblings = []
    try:
        for sib in siblings:
            sib.lower()
    except Exception:
        pass
    try:
        dock.setVisible(True)
    except Exception:
        pass
    try:
        dock.raise_()
    except Exception:
        pass

    if siblings:
        try:
            title = dock.windowTitle()
            for tb in window.findChildren(QTabBar):
                for i in range(tb.count()):
                    if tb.tabText(i) == title:
                        tb.setCurrentIndex(i)
                        return
        except Exception:
            pass


def _dock_is_front(dock):
    if dock is None:
        return False
    try:
        if not dock.isVisible():
            return False
    except Exception:
        return False
    try:
        siblings = dock.tabifiedDockWidgets()
    except Exception:
        siblings = []
    return not siblings


def setup(app) -> None:
    global _PANEL_DOCK

    window = app.window

    toolbar = QToolBar(tr(TITLE), window)
    toolbar.setObjectName(TOOLBAR_OBJECT_NAME)
    toolbar.setWindowTitle(tr(TITLE))

    # Tamanho oficial do IngeTrazo (Appearance ▸ Toolbar icons:
    # Normal 24 px / Extra large 40 px), lido via views.icons.toolbar_icon_px().
    apply_icon_size(toolbar)

    # Reaplica quando o usuário muda a preferência em runtime.
    def _sync_toolbar_icon_size(*_a, **_k):
        apply_icon_size(toolbar)
    try:
        window.iconSizeChanged.connect(_sync_toolbar_icon_size)
    except Exception:
        pass

    submenu = None
    add_menu = getattr(app, "add_menu", None)
    if callable(add_menu):
        try:
            submenu = add_menu(tr(TITLE))
        except Exception:
            submenu = None

    panel = None
    try:
        panel = make_panel(app, window)

        from _dynamic_sky_tools.dynamic_sky import run as dynamic_sky_run
        panel.executar_requisitado.connect(
            lambda params: dynamic_sky_run(app, params))

        add_panel = getattr(app, "add_panel", None)
        if callable(add_panel):
            dock = add_panel(tr(TITLE), panel, name=KEY, stretch=1)
            _PANEL_DOCK = dock

            try:
                set_icon = getattr(app, "_set_panel_icon", None)
                icon = load_icon("dynamic_sky", window)
                if callable(set_icon) and not icon.isNull():
                    set_icon(dock, icon)
                elif hasattr(dock, "setWindowIcon") and not icon.isNull():
                    dock.setWindowIcon(icon)
            except Exception:
                pass
    except Exception as exc:
        print(f"[{KEY}] could not create panel: {exc}")
        import traceback
        traceback.print_exc()

    panel_icon_name = "panel"
    actions_for_theme = []

    action_show_panel = QAction(
        load_icon(panel_icon_name, window),
        tr("Show Panel"), window)
    action_show_panel.setToolTip(tr("Show or hide the plugin side panel."))
    action_show_panel.setCheckable(True)
    try:
        action_show_panel.setChecked(
            _PANEL_DOCK.isVisible() if _PANEL_DOCK is not None else True)
    except Exception:
        action_show_panel.setChecked(True)

    def _toggle_or_show_panel(_checked=False):
        try:
            d = _PANEL_DOCK
            if d is None:
                return
            if _dock_is_front(d):
                d.hide()
                return
            _bring_dock_to_front(window, d)
            try:
                w = d.widget()
                if w is not None:
                    w.setFocus()
            except Exception:
                pass
            try:
                window.raise_()
                window.activateWindow()
            except Exception:
                pass
        except Exception as exc:
            print(f"[{KEY}] _toggle_or_show_panel falhou: {exc}")

    action_show_panel.triggered.connect(_toggle_or_show_panel)

    if _PANEL_DOCK is not None:
        try:
            _PANEL_DOCK.visibilityChanged.connect(
                action_show_panel.setChecked)
        except Exception:
            pass

    toolbar.addAction(action_show_panel)
    if submenu is not None:
        submenu.addAction(action_show_panel)
    actions_for_theme.append((action_show_panel, panel_icon_name))

    for cmd in COMMANDS:
        if cmd.get("separator_before"):
            toolbar.addSeparator()
            if submenu is not None:
                submenu.addSeparator()

        spec = cmd["spec"]
        name = spec.get("name", "Tool")
        icon_name = spec.get("icon", "")
        tip = tr(spec.get("tip", ""))
        icon = load_icon(icon_name, window)
        action = QAction(icon, tr(name), window)

        if tip:
            action.setToolTip(tip)
            action.setStatusTip(tip)

        tool_name = cmd.get("tool")
        tool_module = TOOLS.get(tool_name)
        if tool_module and hasattr(tool_module, "run"):
            action.triggered.connect(
                lambda _checked=False, t=tool_module: t.run(app, {}))
        else:
            action.triggered.connect(
                lambda _checked=False, n=name: QMessageBox.information(
                    app.window, tr(TITLE),
                    tr("{name}: not implemented yet.").format(name=n)))

        toolbar.addAction(action)
        if submenu is not None:
            submenu.addAction(action)

        if icon_name:
            actions_for_theme.append((action, icon_name))

    _place_toolbar(window, toolbar)

    try:
        Watch = _make_theme_watch_class()
        watch = Watch(actions_for_theme,
                      lambda acts: _refresh_icons(window, acts))
        window.installEventFilter(watch)
        toolbar._dynamic_sky_watch = watch
    except Exception:
        pass