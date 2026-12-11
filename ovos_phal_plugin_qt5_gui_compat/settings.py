# Copyright OpenVoiceOS contributors.
# Absorbed from OpenVoiceOS/ovos-gui-plugin-shell-companion (Apache-2.0).
# Licensed under the Apache License, Version 2.0; see LICENSE and NOTICE.
"""The device settings pages of ovos-shell.

The Settings button of the pull-down menu sends mycroft.device.settings and the
Wi-Fi button sends ovos.phal.wifi.plugin.user.activated. On a satellite nothing
else answers them, so this module shows the settings pages of the archived
ovos-gui-plugin-shell-companion. All pages load in AdditionalSettings.qml, which
loads the page that sessionData.state names. A page sends its navigation as a
GUI event, which arrives as "<SKILL_ID>.<event>".
"""
import platform
import socket
from importlib import metadata
from os.path import dirname, join

from ovos_bus_client.apis.gui import GUIInterface
from ovos_bus_client.message import Message
from ovos_config import Configuration
from ovos_utils import network_utils

from ovos_phal_plugin_qt5_gui_compat.brightness import BrightnessManager
from ovos_phal_plugin_qt5_gui_compat.color_manager import ColorManager
from ovos_phal_plugin_qt5_gui_compat.config_ui import ConfigUIManager

GUI_DIR = join(dirname(__file__), "gui", "qt5")
SKILL_ID = "ovos-phal-plugin-qt5-gui-compat"
PACKAGE_PREFIXES = ("ovos", "hivemind", "mycroft")
# the config section of ovos-gui-plugin-shell-companion, kept so that its settings carry over
COMPANION_CONFIG = "ovos-gui-plugin-shell-companion"


def package_versions():
    """The installed OVOS and HiveMind packages, as a sorted list of name and version."""
    found = {}
    for dist in metadata.distributions():
        name = dist.metadata["Name"]
        if name and name.lower().startswith(PACKAGE_PREFIXES):
            found[name.lower().replace("_", "-")] = dist.version
    return sorted(found.items())


class DeviceSettings:
    def __init__(self, bus, config=None):
        self.bus = bus
        self.config = config if config is not None else \
            Configuration().get("gui", {}).get(COMPANION_CONFIG, {})
        self.gui = GUIInterface(skill_id=SKILL_ID, bus=bus, ui_directories={"qt5": GUI_DIR})
        self.about_extra = {}
        self.ip = ""
        self.color_manager = ColorManager(bus)
        self.bright = BrightnessManager(bus, self.config)
        self.config_ui = ConfigUIManager(bus)

        self.handlers = {
            "mycroft.device.settings": self.show_menu,
            "ovos.phal.wifi.plugin.user.activated": self.show_wifi,
            "ovos.phal.configuration.provider.get.response": self.show_config_group,
            "ovos.phal.configuration.provider.list.groups.response": self.show_config_groups,
            "smartspeaker.extension.extend.about": self.extend_about,
            "ovos.phal.nm.scan.complete": self.on_scan_complete,
            "ovos.phal.nm.get.info.response": self.on_network_info,
            "ovos.phal.nm.connection.successful": self.on_connected,
            "ovos.phal.nm.connection.failure": self.on_connection_failure,
            "ovos.phal.nm.disconnection.successful": self.on_disconnected,
            "ovos.phal.nm.disconnection.failure": self.on_disconnection_failure,
        }
        for msg_type, handler in self.handlers.items():
            bus.on(msg_type, handler)

        pages = {
            "mycroft.device.settings": "settingspage",
            "mycroft.device.settings.ssh": "ssh_settings",
            "mycroft.device.settings.developer": "developer_settings",
            "mycroft.device.settings.customize": "customize_settings",
            "mycroft.device.settings.create.theme": "customize_theme",
            "mycroft.device.settings.factory": "factory_settings",
            "mycroft.device.settings.wallpapers": "wallpaper_settings",
        }
        for event, page in pages.items():
            self.gui.register_handler(event, lambda m, p=page: self.show(p))
        self.gui.register_handler("mycroft.device.settings.wifi", self.show_wifi)
        self.gui.register_handler("mycroft.device.settings.homescreen", self.show_homescreens)
        self.gui.register_handler("mycroft.device.set.idle", self.set_homescreen)
        self.gui.register_handler("mycroft.device.show.idle", self.show_idle)
        self.gui.register_handler("mycroft.device.settings.about.page", self.show_about)
        self.gui.register_handler("mycroft.device.settings.display", self.show_display)
        self.gui.register_handler("speaker.extension.display.set.auto.dim", self.set_auto_dim)
        self.gui.register_handler("speaker.extension.display.set.auto.nightmode", self.set_auto_nightmode)

    def show(self, page):
        self.gui["state"] = "settings/" + page
        self.gui.show_page("AdditionalSettings", override_idle=True)

    def show_menu(self, message):
        self.show("settingspage")

    def show_idle(self, message):
        self.gui.release()
        self.bus.emit(Message("homescreen.manager.show_active"))

    def show_homescreens(self, message):
        screens = self.bus.wait_for_response(Message("homescreen.manager.list"), timeout=2)
        active = self.bus.wait_for_response(Message("homescreen.manager.get_active"), timeout=2)
        self.gui["idleScreenList"] = {"screenBlob": screens.data["homescreens"] if screens else []}
        self.gui["selectedScreen"] = active.data["homescreen"] if active else None
        self.show("homescreen_settings")

    def set_homescreen(self, message):
        self.bus.emit(Message("homescreen.manager.set_active", {"id": message.data["selected"]}))
        self.gui["selectedScreen"] = message.data["selected"]

    def show_display(self, message):
        self.gui["display_auto_dim"] = self.config.get("auto_dim", False)
        self.gui["display_auto_nightmode"] = self.config.get("auto_nightmode", False)
        self.show("display_settings")

    def set_auto_dim(self, message):
        if message.data.get("auto_dim"):
            self.bright.start_auto_dim()
        else:
            self.bright.stop_auto_dim()

    def set_auto_nightmode(self, message):
        if message.data.get("auto_nightmode"):
            self.bright.start_auto_night_mode()
        else:
            self.bright.stop_auto_night_mode()

    def show_config_group(self, message):
        self.gui["groupName"] = message.data["groupName"]
        self.gui["groupConfigurationData"] = message.data["settingsMetaData"]
        self.show("configuration_generator_display")

    def show_config_groups(self, message):
        self.gui["groupList"] = message.data["groups"]
        self.show("configuration_groups_display")

    # About
    def about_data(self):
        uname = platform.uname()
        rows = [("Hostname", socket.gethostname()),
                ("Local Address", self.ip or network_utils.get_ip()),
                ("Kernel Version", uname.release),
                ("Python Version", platform.python_version())]
        rows += list(self.about_extra.items()) + package_versions()
        return {"display_list": [{"display_key": k, "display_value": v} for k, v in rows]}

    def show_about(self, message):
        self.gui["system_info"] = self.about_data()
        self.show("about_page")
        self.bus.emit(Message("ovos.phal.nm.get.info"))

    def extend_about(self, message):
        for item in message.data["display_list"]:
            self.about_extra[item["display_key"]] = item["display_value"]

    # Wi-Fi, through ovos-PHAL-plugin-network-manager
    def show_wifi(self, message):
        self.gui["networks"] = []
        self.gui["ssid"] = ""
        self.gui["wifi_status"] = "Scanning"
        self.show("wifi_settings")
        self.bus.emit(Message("ovos.phal.nm.get.info"))
        self.bus.emit(Message("ovos.phal.nm.scan"))

    def on_scan_complete(self, message):
        seen = set()
        networks = []
        for net in message.data["networks"]:
            if net["ssid"] and net["ssid"] not in seen:
                seen.add(net["ssid"])
                networks.append({"ssid": net["ssid"], "secured": net["security"] not in ("", "--")})
        self.gui["networks"] = networks
        self.gui["wifi_status"] = ""

    def on_network_info(self, message):
        self.gui["ssid"] = message.data["ssid"] or ""
        self.ip = ", ".join(message.data["interfaces"].values())
        self.gui["ip"] = self.ip
        if self.gui.get("state") == "settings/about_page":
            self.gui["system_info"] = self.about_data()

    def on_connected(self, message):
        self.gui["ssid"] = message.data["connection_name"]
        self.gui["wifi_status"] = "Connected to " + message.data["connection_name"]
        self.bus.emit(Message("ovos.phal.nm.get.info"))

    def on_connection_failure(self, message):
        self.gui["wifi_status"] = message.data["errorMessage"]

    def on_disconnected(self, message):
        self.gui["ssid"] = ""
        self.gui["wifi_status"] = "Disconnected from " + message.data["connection_name"]

    def on_disconnection_failure(self, message):
        self.gui["wifi_status"] = "Could not disconnect"

    def shutdown(self):
        for msg_type, handler in self.handlers.items():
            self.bus.remove(msg_type, handler)
        self.gui.shutdown()
