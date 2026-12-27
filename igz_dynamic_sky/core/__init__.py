# SPDX-License-Identifier: GPL-3.0-or-later
"""Dynamic Sky — helpers puros (i18n, ícones com tema dinâmico, icon size)."""

import json
import os

from PySide6.QtCore import QByteArray, QRect, QSize, Qt
from PySide6.QtGui import (
    QColor,
    QIcon,
    QIconEngine,
    QPainter,
    QPalette,
    QPixmap,
)
from PySide6.QtSvg import QSvgRenderer

_HERE = os.path.dirname(os.path.abspath(__file__))
_PLUGIN_ROOT = os.path.dirname(_HERE)
_ICONS_DIR = os.path.join(_PLUGIN_ROOT, "icons")
_I18N_DIR = os.path.join(_PLUGIN_ROOT, "i18n")

_SOURCE_LANG = "en"
_catalog: dict = {}
_catalog_cache: dict = {}
_active_lang = None

_svg_cache: dict[str, str] = {}


# --------------------------------------------------------------------------- i18n

def _plugin_lang() -> str:
    try:
        from core.i18n import current_language
        return current_language() or _SOURCE_LANG
    except Exception:
        return _SOURCE_LANG


def _load_catalog(lang: str) -> dict:
    if lang in _catalog_cache:
        return _catalog_cache[lang]
    catalog: dict = {}
    try:
        path = os.path.join(_I18N_DIR, lang + ".json")
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        catalog = {str(k): str(v) for k, v in data.items()
                   if not str(k).startswith("_")}
    except Exception:
        catalog = {}
    _catalog_cache[lang] = catalog
    return catalog


def tr(text: str, **kwargs) -> str:
    global _catalog, _active_lang
    lang = _plugin_lang()
    if lang != _active_lang:
        _active_lang = lang
        _catalog = {} if lang == _SOURCE_LANG else _load_catalog(lang)
    out = _catalog.get(text)
    if out is None:
        try:
            from core.i18n import tr as app_tr
            out = app_tr(text)
        except Exception:
            out = text
    if kwargs:
        try:
            out = out.format(**kwargs)
        except (KeyError, IndexError, ValueError):
            out = text.format(**kwargs)
    return out


# --------------------------------------------------------------------------- theme colours

def _theme_ink() -> QColor:
    """Cor das linhas: respeita 'Icon line colour' e o tema Light/Dark."""
    try:
        from views.theme import icon_ink
        c = icon_ink()
        if isinstance(c, QColor) and c.isValid():
            return c
    except Exception:
        pass
    try:
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance()
        if app is not None:
            return app.palette().color(QPalette.ColorRole.WindowText)
    except Exception:
        pass
    return QColor(40, 44, 52)


def _theme_accent() -> QColor:
    """Cor de destaque: respeita 'Accent colour'."""
    try:
        from views.theme import accent_color
        c = accent_color()
        if isinstance(c, QColor) and c.isValid():
            return c
    except Exception:
        pass
    return QColor(232, 116, 42)


# --------------------------------------------------------------------------- SVG theme engine

def _read_svg(path: str) -> str:
    if path in _svg_cache:
        return _svg_cache[path]
    try:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
    except Exception:
        text = ""
    _svg_cache[path] = text
    return text


def _renderer_for(path: str) -> QSvgRenderer:
    text = _read_svg(path)
    if not text:
        return QSvgRenderer()
    ink = _theme_ink().name()
    accent = _theme_accent().name()
    data = (
        text
        .replace("currentColor", ink)
        .replace("__ACCENT__", accent)
        .replace("var(--accent)", accent)
        .replace("var(--icon-accent)", accent)
    ).encode("utf-8")
    return QSvgRenderer(QByteArray(data))


class _SvgThemeEngine(QIconEngine):
    """Desenha o SVG em qualquer tamanho com ink/accent atuais.

    A espessura do traço fica no viewBox do SVG e escala proporcionalmente
    ao tamanho pedido — mesma convenção dos ícones nativos do IngeTrazo.
    """

    def __init__(self, svg_path: str) -> None:
        super().__init__()
        self._path = svg_path

    def clone(self):
        return _SvgThemeEngine(self._path)

    def key(self):
        return (
            f"igz_dynamic_sky:{self._path}:"
            f"{_theme_ink().name()}:{_theme_accent().name()}"
        )

    def paint(self, painter, rect, mode, state):
        r = _renderer_for(self._path)
        if not r.isValid():
            return
        painter.save()
        if mode == QIcon.Disabled:
            painter.setOpacity(painter.opacity() * 0.35)
        painter.setRenderHint(QPainter.Antialiasing, True)
        r.render(painter, rect)
        painter.restore()

    def pixmap(self, size, mode, state):
        pm = QPixmap(size)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        self.paint(p, QRect(0, 0, size.width(), size.height()), mode, state)
        p.end()
        return pm


def load_icon(base_name: str, window=None) -> QIcon:
    """Carrega um SVG que segue ink, Icon line colour e Accent do tema.

    Só existe o ícone padrão (``<base_name>.svg``) — não há mais variantes
    ``_light.svg``.
    """
    if not base_name or not os.path.isdir(_ICONS_DIR):
        return QIcon()
    if base_name.endswith(".svg"):
        base_name = base_name[:-4]

    path = os.path.join(_ICONS_DIR, base_name + ".svg")
    if os.path.isfile(path):
        return QIcon(_SvgThemeEngine(path))
    return QIcon()


# --------------------------------------------------------------------------- icon size

def toolbar_icon_size() -> QSize:
    """Tamanho oficial dos ícones de toolbar do IngeTrazo (px).

    Lê a preferência via ``views.icons.toolbar_icon_px()`` (que reflete
    'Appearance ▸ Toolbar icons: Normal (24 px) / Extra large (40 px)').
    Cai para 24 px se o host não expuser a API.
    """
    try:
        from views.icons import toolbar_icon_px
        px = int(toolbar_icon_px())
        if px > 0:
            return QSize(px, px)
    except Exception:
        pass
    return QSize(24, 24)


def apply_icon_size(toolbar) -> None:
    """Aplica o tamanho oficial na QToolBar (idempotente)."""
    if toolbar is None:
        return
    try:
        size = toolbar_icon_size()
        if size.isValid():
            toolbar.setIconSize(size)
    except Exception:
        pass


__all__ = [
    "load_icon",
    "tr",
    "toolbar_icon_size",
    "apply_icon_size",
]