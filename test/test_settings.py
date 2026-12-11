import os
import re

from ovos_bus_client.message import Message
from ovos_utils.fakebus import FakeBus

from ovos_phal_plugin_qt5_gui_compat.settings import DeviceSettings, GUI_DIR, package_versions

# every message that a page button sends, and the PHAL plugin that handles it
BUTTONS = {
    "ovos.phal.wifi.plugin.user.activated": "this plugin",
    "ovos.wallpaper.manager.change.wallpaper": "ovos-PHAL-plugin-wallpaper-manager",
    "mycroft.device.settings.ssh": "this plugin",
    "mycroft.device.settings.about": "this plugin",
    "mycroft.device.settings": "this plugin",
    "system.reboot": "ovos-PHAL-plugin-system",
    "system.shutdown": "ovos-PHAL-plugin-system",
    "system.display.homescreen": "this plugin (__init__)",
    "system.ssh.enable": "ovos-PHAL-plugin-system",
    "system.ssh.disable": "ovos-PHAL-plugin-system",
    "ovos.phal.nm.scan": "ovos-PHAL-plugin-network-manager",
    "ovos.phal.nm.connect": "ovos-PHAL-plugin-network-manager",
    "ovos.phal.nm.connect.open.network": "ovos-PHAL-plugin-network-manager",
    "ovos.phal.nm.disconnect": "ovos-PHAL-plugin-network-manager",
}


class Recorder:
    def __init__(self):
        self.bus = FakeBus()
        self.seen = []
        self.shown = []
        self.bus.on("message", lambda m: self.seen.append(m))
        self.bus.on("gui.page.show", lambda m: self.shown.append(m.data["page_names"]))
        self.settings = DeviceSettings(self.bus)

    def types(self):
        return [__import__("json").loads(m)["type"] if isinstance(m, str) else m.msg_type
                for m in self.seen]


def test_settings_button_shows_the_menu():
    r = Recorder()
    r.bus.emit(Message("mycroft.device.settings"))
    assert r.shown == [["settings_menu"]]


def test_wifi_button_shows_the_wifi_page_and_asks_for_a_scan():
    r = Recorder()
    r.bus.emit(Message("ovos.phal.wifi.plugin.user.activated"))
    assert r.shown == [["settings_wifi"]]
    assert "ovos.phal.nm.scan" in r.types()
    assert r.settings.gui["wifi_status"] == "Scanning"


def test_scan_result_fills_the_network_list():
    r = Recorder()
    r.bus.emit(Message("ovos.phal.wifi.plugin.user.activated"))
    r.bus.emit(Message("ovos.phal.nm.scan.complete", {"networks": [
        {"ssid": "home", "security": "WPA2"}, {"ssid": "cafe", "security": ""},
        {"ssid": "home", "security": "WPA2"}, {"ssid": "", "security": "WPA2"}]}))
    assert r.settings.gui["networks"] == [{"ssid": "home", "secured": True},
                                    {"ssid": "cafe", "secured": False}]
    assert r.settings.gui["wifi_status"] == ""


def test_network_info_and_connection_results_update_the_page():
    r = Recorder()
    r.bus.emit(Message("ovos.phal.nm.get.info.response",
                       {"ssid": "home", "signal": 80, "interfaces": {"wlan0": "10.0.0.5"}}))
    assert (r.settings.gui["ssid"], r.settings.gui["ip"]) == ("home", "10.0.0.5")
    r.bus.emit(Message("ovos.phal.nm.connection.failure", {"errorCode": 1, "errorMessage": "Connection Failed"}))
    assert r.settings.gui["wifi_status"] == "Connection Failed"
    r.bus.emit(Message("ovos.phal.nm.disconnection.successful", {"connection_name": "home"}))
    assert (r.settings.gui["ssid"], r.settings.gui["wifi_status"]) == ("", "Disconnected from home")


def test_about_page_shows_hostname_and_package_versions(monkeypatch):
    monkeypatch.setattr("socket.gethostname", lambda: "mark2")
    r = Recorder()
    r.bus.emit(Message("mycroft.device.settings.about"))
    assert r.shown == [["settings_about"]]
    assert r.settings.gui["hostname"] == "mark2"
    assert {"name": "ovos-bus-client", "version": __import__("importlib.metadata").metadata.version("ovos-bus-client")} \
        in r.settings.gui["packages"]
    assert "ovos.phal.nm.get.info" in r.types()
    r.bus.emit(Message("ovos.phal.nm.get.info.response",
                       {"ssid": None, "signal": None, "interfaces": {"eth0": "10.0.0.9"}}))
    assert r.settings.gui["ip"] == "10.0.0.9"


def test_ssh_page_and_status():
    r = Recorder()
    r.bus.emit(Message("mycroft.device.settings.ssh"))
    assert r.shown == [["settings_ssh"]]
    r.bus.emit(Message("system.ssh.enabled", {"display": False}))
    assert r.settings.gui["ssh_status"] == "SSH is enabled"
    r.bus.emit(Message("system.ssh.disabled", {"display": False}))
    assert r.settings.gui["ssh_status"] == "SSH is disabled"


def test_package_versions_are_sorted_ovos_packages():
    names = [p["name"] for p in package_versions()]
    assert names == sorted(names)
    assert all(re.match(r"(ovos|hivemind|mycroft)", n) for n in names)


def test_every_button_message_is_listed():
    sent = set()
    for name in os.listdir(GUI_DIR):
        with open(os.path.join(GUI_DIR, name)) as f:
            sent.update(re.findall(r'sendRequest\("([^"]+)"', f.read()))
    assert sent == set(BUTTONS)


def test_a_settings_page_replaces_the_previous_one():
    r = Recorder()
    removed = []
    r.bus.on("gui.page.delete.all", lambda m: removed.append(m.data["except"]))
    r.bus.emit(Message("mycroft.device.settings"))
    r.bus.emit(Message("mycroft.device.settings.about"))
    assert removed == [["settings_menu"], ["settings_about"]]
