"""The archived Qt5 GUI (ovos-shell, mycroft-gui) on a HiveMind satellite.

PHAL on a satellite runs inside the satellite process, on the HiveMind bus. This
plugin runs ovos-gui on the satellite's internal bus, serves the core bus
endpoint the Qt5 client needs, and shows the home screen.

Config:
  host: the address of the core bus endpoint, default 127.0.0.1. Use another
        loopback address, such as 127.0.0.2, when ovos-messagebus runs on the
        same device.
  examples_enabled: show the utterance examples that skills register, default false.
  examples_prefix, randomize_examples, persistent_menu_hint: as in ovos-skill-homescreen.
  homescreen_weather: answer the weather request of the home screen with
        Open-Meteo, default true. Set false when a weather skill answers it.

The plugin also shows the device settings pages of ovos-shell (theme editor,
display, wallpaper, Wi-Fi, SSH, developer, factory reset, about) for the
Settings and Wi-Fi buttons of the pull-down menu. These pages and their handlers
come from the archived OpenVoiceOS/ovos-gui-plugin-shell-companion. Their
config (auto_dim, auto_nightmode, sunrise_time, sunset_time and the brightness
levels) is in gui.ovos-gui-plugin-shell-companion of mycroft.conf.
"""
from ovos_bus_client.util.scheduler import EventScheduler
from ovos_plugin_manager.templates.phal import PHALPlugin

from ovos_phal_plugin_qt5_gui_compat import hivemind
from ovos_phal_plugin_qt5_gui_compat.homescreen import Homescreen
from ovos_phal_plugin_qt5_gui_compat.relay import start_relay
from ovos_phal_plugin_qt5_gui_compat.settings import DeviceSettings
from ovos_phal_plugin_qt5_gui_compat.weather import HomescreenWeather


class Qt5GUICompatPlugin(PHALPlugin):
    def __init__(self, bus=None, config=None):
        super().__init__(bus=bus, name="ovos-phal-plugin-qt5-gui-compat", config=config)
        local_bus = self.bus.internal_bus
        gui_bus = hivemind.LocalGUIBus(self.bus)
        hivemind.start_gui_service(gui_bus)
        on_connect = hivemind.answer_alive_checks(self.bus)
        # the home button of ovos-shell
        local_bus.on("system.display.homescreen",
                     lambda m: local_bus.emit(m.forward("homescreen.manager.show_active")))
        # the shell sends the OCP search queries on this endpoint
        self.stop_relay = start_relay(gui_bus, self.config.get("host", "127.0.0.1"), on_connect)
        # ovos-core runs the event scheduler, and a satellite has no ovos-core:
        # the skills in this process need one for their timers, such as the clock
        self.scheduler = EventScheduler(local_bus, schedule_file="qt5_gui_schedule.json")
        self.weather = HomescreenWeather(local_bus) if self.config.get("homescreen_weather", True) else None
        self.settings = DeviceSettings(local_bus)
        self.homescreen = Homescreen(local_bus, self.config)

    def shutdown(self):
        self.stop_relay()
        self.settings.shutdown()
        if self.weather:
            self.weather.shutdown()
        self.homescreen.shutdown()
        self.scheduler.shutdown()
        super().shutdown()
