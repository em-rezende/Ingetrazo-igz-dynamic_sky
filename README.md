# Dynamic Sky (`igz_dynamic_sky`)

**Dynamic Sky** is an open-source plugin for **IngeTrazo** that adds real-time time-of-day sky and ground color presets, CIE sky models, and custom two-color sky gradients directly to the viewport style.


- **Author:** Ezequiel M. Rezende
- **Date:** 2026-12-27
- **Version:** 1.0.1
- **License:** [GPL-3.0-or-later](https://www.gnu.org/licenses/gpl-3.0.html)
  (same as IngeTrazo — see [LICENSE](https://github.com/ingelibre/ingetrazo/blob/main/LICENSE))
  
---

![Dynamic Sky panel in IngeTrazo](screenshots/igz_dynamic_sky.png)

---

## Features

* **Time-of-Day Presets & Kelvin Color Temperature:** Includes built-in presets (*Dawn*, *Morning*, *Noon*, *Afternoon*, *Dusk*, and *Night*) as well as continuous `HH:MM` time selection mapped to correlated color temperature (`2000K`–`9000K`).
* **CIE Sky Models:** Supports presets modeled after **CIE Clear Sky** (*Midday* and *Low Sun*) and **CIE Overcast Sky** (*Day* and *Dusk*), adjusting zenith-to-horizon contrast and ground chroma modulation.
* **Custom Sky Gradient:** Overrides time-based sky calculations with user-selected **Top** and **Horizon** `RGB` color swatches for custom two-color sky gradients or solid backgrounds.
* **Sky & Ground Modes:**
  * **Sky type:** Switch between *Solid*, *Gradient*, or *None*.
  * **Dynamic sky:** Toggle between time-driven dynamic sky colors (*Enable*) and the default static viewport sky (*Disable*).
  * **Dynamic ground:** Modulate a chosen **Reference ground** color across daylight hours (*Enable*), apply it statically with a dedicated **Apply** button (*Disable*), or clear ground overrides (*None*).
* **Shadows Synchronization:** Reads the active time of day directly from the IngeTrazo **Shadows** panel when enabled in *Custom* mode.
* **Live Sky Preview:** Displays a real-time gradient and ground preview inside the dockable side panel along with the active time, Kelvin color temperature, and rendering mode.
* **Persistent Settings & Localization:** Automatically persists all panel settings and collapsible section states via `QSettings`, and includes localization files for 7 languages (`en`, `pt-BR`, `es`, `it`, `de`, `fr`, and `zh`).
* **Theme-Aware Icons & Toolbar:** The icons are drawn from the bundled SVG with the colours of the IngeTrazo theme (*Icon line colour* and *Accent*), so a single `icons/*.svg` per icon is enough; the toolbar follows *Appearance ▸ Toolbar icons* (24 px / 40 px) and re-applies it when the preference changes.

---

## Directory Structure

```text
igz_dynamic_sky/            # the plugin itself: this folder is what you install
├── __init__.py
├── core/
│   ├── __init__.py
│   ├── panel.py
│   └── sky_adapter.py
├── tools/
│   ├── __init__.py
│   └── dynamic_sky.py
├── icons/
│   ├── dynamic_sky.svg
│   └── panel.svg
└── i18n/
    ├── de.json
    ├── en.json
    ├── es.json
    ├── fr.json
    ├── it.json
    ├── pt-BR.json
    └── zh.json

screenshots/                # repository material, not part of the plugin
└── igz_dynamic_sky.png
```

---

## Requirements

* **IngeTrazo** 3D CAD (with Python / PySide6 plugin support)
* Operating Systems: Windows 10/11 or Linux (Ubuntu 24.04 / 26.04)

---

## Installation

1. Download or clone this repository into your IngeTrazo user plugins directory:
* **Windows:**
```text
%APPDATA%\IngeTrazo\plugins\igz_dynamic_sky

```


* **Linux:**
```text
~/.local/share/ingetrazo/plugins/igz_dynamic_sky

```




2. Restart **IngeTrazo** or reload plugins from the application menu.
3. Open the **Dynamic Sky** panel from the plugin toolbar or menu.

---

## Usage

1. **Select a Preset or Time:** Choose a preset (such as *Noon (12:00)*, *CIE Clear Sky (12:00)*, or *CIE Overcast Day (12:00)*) or set a custom **Time of day** (`HH:MM`).
2. **Configure Sky Type & Mode:** Pick *Gradient*, *Solid*, or *None* under **Sky type**, and keep **Dynamic sky** set to *Enable* for time-driven colors.
3. **Custom Sky Colors (Optional):** Check **Use custom sky gradient colors** and click the **Top** and **Horizon** color swatches to pick custom `RGB` colors.
4. **Configure Ground (Optional):** Set **Dynamic ground** to *Enable* (time-modulated) or *Disable* (static), click the **Reference ground** swatch to choose a color, or click the inline **Apply** button to apply the ground color immediately.
5. **Apply to Viewport:** Enable **Update style** if you want changes to increment the active scene version, then click **Apply** to update the viewport. Use **Reset** to restore default values.

---

## Localization

The interface automatically adapts to the active IngeTrazo language using JSON translation dictionaries located in `i18n/`:

| Code | Language |
| --- | --- |
| `en` | English (Default) |
| `pt-BR` | Portuguese (Brazil) |
| `es` | Spanish |
| `it` | Italian |
| `de` | German |
| `fr` | French |
| `zh` | Chinese |

---

## Developer & Attribution

* **Author:** Ezequiel M. Rezende — **ARK-Z ARQUITETURA**
* **Website:** <https://em-rezende.github.io>
* **Email:** <emrezende@gmail.com>

---

## License

This project is free software licensed under the **GNU General Public License v3.0 or later (GPL-3.0-or-later)**. See the `LICENSE` file for details.
