"""The device settings pages of the pull-down menu of ovos-shell.

The Settings button sends mycroft.device.settings and the Wi-Fi button sends
ovos.phal.wifi.plugin.user.activated. Nothing else in OVOS answers them on a
satellite, so this module shows the pages, and the page buttons send the
messages that the PHAL plugins handle.
"""
import socket
from importlib import metadata
from os.path import dirname, join

from ovos_bus_client.apis.gui import GUIInterface
from ovos_bus_client.message import Message

GUI_DIR = join(dirname(__file__), "gui", "qt5")
SKILL_ID = "ovos-phal-plugin-qt5-gui-compat"
PACKAGE_PREFIXES = ("ovos", "hivemind", "mycroft")


def package_versions():
    """The installed OVOS and HiveMind packages, as a sorted list of name and version."""
    found = {}
    for dist in metadata.distributions():
        name = dist.metadata["Name"]
        if name and name.lower().startswith(PACKAGE_PREFIXES):
            found[name.lower().replace("_", "-")] = dist.version
    return [{"name": n, "version": v} for n, v in sorted(found.items())]


class DeviceSettings:
    def __init__(self, bus):
        self.bus = bus
        self.gui = GUIInterface(skill_id=SKILL_ID, bus=bus, ui_directories={"qt5": GUI_DIR})
        self.handlers = {
            "mycroft.device.settings": self.show_menu,
            "mycroft.device.settings.about": self.show_about,
            "mycroft.device.settings.ssh": self.show_ssh,
            "ovos.phal.wifi.plugin.user.activated": self.show_wifi,
            "ovos.phal.nm.scan.complete": self.on_scan_complete,
            "ovos.phal.nm.get.info.response": self.on_network_info,
            "ovos.phal.nm.connection.successful": self.on_connected,
            "ovos.phal.nm.connection.failure": self.on_connection_failure,
            "ovos.phal.nm.disconnection.successful": self.on_disconnected,
            "ovos.phal.nm.disconnection.failure": self.on_disconnection_failure,
            "system.ssh.enabled": self.on_ssh_enabled,
            "system.ssh.disabled": self.on_ssh_disabled,
        }
        for msg_type, handler in self.handlers.items():
            bus.on(msg_type, handler)

    def show(self, page):
        self.gui.show_page(page, override_idle=True, remove_others=True)

    def show_menu(self, message):
        self.show("settings_menu")

    def show_about(self, message):
        self.gui["hostname"] = socket.gethostname()
        self.gui["ip"] = ""
        self.gui["packages"] = package_versions()
        self.show("settings_about")
        self.bus.emit(Message("ovos.phal.nm.get.info"))

    def show_ssh(self, message):
        self.gui["ssh_status"] = ""
        self.show("settings_ssh")

    def show_wifi(self, message):
        self.gui["networks"] = []
        self.gui["ssid"] = ""
        self.gui["wifi_status"] = "Scanning"
        self.show("settings_wifi")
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
        self.gui["ip"] = ", ".join(message.data["interfaces"].values())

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

    def on_ssh_enabled(self, message):
        self.gui["ssh_status"] = "SSH is enabled"

    def on_ssh_disabled(self, message):
        self.gui["ssh_status"] = "SSH is disabled"

    def shutdown(self):
        for msg_type, handler in self.handlers.items():
            self.bus.remove(msg_type, handler)
