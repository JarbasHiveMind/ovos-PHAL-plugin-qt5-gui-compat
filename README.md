# ovos-PHAL-plugin-qt5-gui-compat

This PHAL plugin shows the archived Qt5 GUI (ovos-shell, mycroft-gui) on a HiveMind voice satellite, for example a Mycroft Mark II.

The skills run on hivemind-core, and the GUI is local to the satellite. The plugin runs in the satellite process and does these steps:

- It runs ovos-gui on the internal bus of the satellite.
- It serves the core bus endpoint that the Qt5 client connects to, `ws://127.0.0.1:8181/core`.
- It sends each message that the OVOS spec renamed to the Qt5 client under its legacy name too, for example `recognizer_loop:record_end`.
- It answers the alive checks that close the splash screen of ovos-shell.
- It loads the idle display skill in the satellite process.
- It shows the home screen when you push the home button of ovos-shell.

Only the OCP search queries go to hivemind-core. All other GUI messages stay on the satellite.

## Install

```bash
uv pip install ovos-phal-plugin-qt5-gui-compat ovos-skill-homescreen
```

Start ovos-shell after the satellite.

## Configuration

`host` is the address of the core bus endpoint. When ovos-messagebus runs on the same device, set another loopback address, for example `127.0.0.2`, and connect the GUI client to it.

```json
{
  "PHAL": {
    "ovos-phal-plugin-qt5-gui-compat": {
      "host": "127.0.0.1",
      "idle_display_skill": "ovos-skill-homescreen.openvoiceos"
    }
  }
}
```

## Home screen weather

A satellite runs no weather skill, so nothing answers the weather request of ovos-skill-homescreen. The plugin answers it with the current weather of [Open-Meteo](https://open-meteo.com), at the `location` of the device configuration. It reports the temperature in the `system_unit` of the device. It keeps the answer for 10 minutes. Set `"homescreen_weather": false` when a weather skill answers the request.
