# ovos-PHAL-plugin-qt5-gui-compat

This PHAL plugin shows the archived Qt5 GUI (ovos-shell, mycroft-gui) on a HiveMind voice satellite, for example a Mycroft Mark II.

The skills run on hivemind-core, and the GUI is local to the satellite. The plugin runs in the satellite process and does these steps:

- It runs ovos-gui on the internal bus of the satellite.
- It serves the core bus endpoint that the Qt5 client connects to, `ws://127.0.0.1:8181/core`.
- It sends each message that the OVOS spec renamed to the Qt5 client under its legacy name too, for example `recognizer_loop:record_end`.
- It answers the alive checks that close the splash screen of ovos-shell.
- It shows the home screen, the page of ovos-skill-homescreen ported into the plugin, in the same GUI namespace, and again when you push the home button of ovos-shell.

Only the OCP search queries go to hivemind-core. All other GUI messages stay on the satellite.

## Install

```bash
uv pip install ovos-phal-plugin-qt5-gui-compat
```

Start ovos-shell after the satellite.

## Configuration

`host` is the address of the core bus endpoint. When ovos-messagebus runs on the same device, set another loopback address, for example `127.0.0.2`, and connect the GUI client to it.

```json
{
  "PHAL": {
    "ovos-phal-plugin-qt5-gui-compat": {
      "host": "127.0.0.1"
    }
  }
}
```

## Home screen weather

A satellite runs no weather skill, so nothing answers the weather request of the home screen. The plugin answers it with the current weather of [Open-Meteo](https://open-meteo.com), at the `location` of the device configuration. It reports the temperature in the `system_unit` of the device. It keeps the answer for 10 minutes. Set `"homescreen_weather": false` when a weather skill answers the request.

## Device settings

The plugin answers `mycroft.device.settings` (the Settings button of the pull-down menu) and `ovos.phal.wifi.plugin.user.activated` (the Wi-Fi button) with the settings pages of the archived [ovos-gui-plugin-shell-companion](https://github.com/OpenVoiceOS/ovos-gui-plugin-shell-companion). A page in the list sends a GUI event, `ovos-phal-plugin-qt5-gui-compat.<event>`, and the plugin shows the next page.

| Page | Button | Message | Handler |
| :--- | :--- | :--- | :--- |
| Settings | Wi-Fi | `mycroft.device.settings.wifi` (GUI event) | this plugin |
| Settings | Homescreen, Customize, Display, Enable SSH, Developer, Factory, About | `mycroft.device.settings.*` (GUI events) | this plugin |
| Settings | Restart Device, Shut Down | `system.reboot`, `system.shutdown` | ovos-PHAL-plugin-system |
| Settings | Home | `mycroft.device.show.idle` (GUI event) | this plugin |
| Customize | Create theme, Save | `ovos.shell.gui.color.scheme.generate` | this plugin |
| Customize | Select a scheme | none: ovos-shell writes `~/.config/OvosTheme` | ovos-shell |
| Display | Auto dim, Night mode | `speaker.extension.display.set.auto.*` (GUI events) | this plugin |
| Display, Wallpapers | Wallpaper controls | `ovos.wallpaper.manager.*` | ovos-PHAL-plugin-wallpaper-manager |
| Homescreen | Select | `mycroft.device.set.idle` (GUI event) | this plugin, then `homescreen.manager.set_active` |
| Developer | Groups, Save | `ovos.phal.configuration.provider.*` | this plugin |
| SSH | Enable, Disable | `system.ssh.enable`, `system.ssh.disable` | ovos-PHAL-plugin-system |
| Factory | Reset buttons | `system.factory.reset` | ovos-PHAL-plugin-system |
| Wi-Fi | Scan, Connect, Disconnect | `ovos.phal.nm.scan`, `ovos.phal.nm.connect`, `ovos.phal.nm.connect.open.network`, `ovos.phal.nm.disconnect` | ovos-PHAL-plugin-network-manager |

The theme editor writes a scheme to `~/.local/share/OVOS/ColorSchemes/<name>.json`, where ovos-shell lists it. `ovos.theme.get` returns the `[ColorScheme]` group of `OvosTheme`.

Auto dim and night mode read `gui.ovos-gui-plugin-shell-companion` of `mycroft.conf`. Night mode uses `sunrise_time` and `sunset_time` (`HH:MM`, default `06:30` and `20:30`).

The Restart, Shut Down, SSH and Factory buttons need ovos-PHAL-plugin-system, as a user plugin or as the admin service.

The settings pages, `settings.py`, `color_manager.py`, `brightness.py` and `config_ui.py` come from OpenVoiceOS/ovos-gui-plugin-shell-companion, under the Apache-2.0 license. See `NOTICE`.

## Home screen

The home screen shows the time, the date, the weather, the wallpaper, the notifications, the timer and alarm widgets, the media widget and the connection state. Skills add their apps with `homescreen.register.app` and their utterance examples with `homescreen.register.examples`. The examples show only when `"examples_enabled": true`. The wallpaper comes from ovos-PHAL-plugin-wallpaper-manager.

The QML and the logic come from OpenVoiceOS/ovos-skill-homescreen (Apache-2.0).
