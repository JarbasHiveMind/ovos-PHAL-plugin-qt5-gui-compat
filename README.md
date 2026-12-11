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

The plugin answers `mycroft.device.settings` (the Settings button of the pull-down menu) and `ovos.phal.wifi.plugin.user.activated` (the Wi-Fi button) with Qt5 pages:

| Page | Button | Message | Handler |
| :--- | :--- | :--- | :--- |
| Settings | Wi-Fi | `ovos.phal.wifi.plugin.user.activated` | this plugin |
| Settings | Next wallpaper | `ovos.wallpaper.manager.change.wallpaper` | ovos-PHAL-plugin-wallpaper-manager |
| Settings | SSH, About | `mycroft.device.settings.ssh`, `mycroft.device.settings.about` | this plugin |
| Settings | Reboot, Shutdown | `system.reboot`, `system.shutdown` | ovos-PHAL-plugin-system |
| Settings | Home | `system.display.homescreen` | this plugin |
| SSH | Enable, Disable | `system.ssh.enable`, `system.ssh.disable` | ovos-PHAL-plugin-system |
| Wi-Fi | Scan, Connect, Disconnect | `ovos.phal.nm.scan`, `ovos.phal.nm.connect`, `ovos.phal.nm.connect.open.network`, `ovos.phal.nm.disconnect` | ovos-PHAL-plugin-network-manager |

The Reboot, Shutdown and SSH buttons need ovos-PHAL-plugin-system to run as a user plugin. When `PHAL.admin.ovos-PHAL-plugin-system.enabled` is true, the plugin waits for the admin service, and no handler answers.

The QML pages are ported from `application/shell/qml/settings` of OpenVoiceOS/mycroft-gui-qt6 and keep its Apache-2.0 license.

## Home screen

The home screen shows the time, the date, the weather, the wallpaper, the notifications, the timer and alarm widgets, the media widget and the connection state. Skills add their apps with `homescreen.register.app` and their utterance examples with `homescreen.register.examples`. The examples show only when `"examples_enabled": true`. The wallpaper comes from ovos-PHAL-plugin-wallpaper-manager.

The QML and the logic come from OpenVoiceOS/ovos-skill-homescreen (Apache-2.0).
