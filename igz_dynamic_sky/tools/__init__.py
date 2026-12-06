# SPDX-License-Identifier: GPL-3.0-or-later
"""Dynamic Sky — tool registrations."""

from __future__ import annotations

from _dynamic_sky_tools import dynamic_sky as _dynamic_sky

ALL: dict[str, object] = {
    "dynamic_sky": _dynamic_sky,
}