import json
import os
import re

import pytest
from ovos_bus_client.message import Message
from ovos_utils.fakebus import FakeBus

from ovos_phal_plugin_qt5_gui_compat.settings import DeviceSettings, GUI_DIR, SKILL_ID, package_versions

# every message that a settings page sends with sendRequest
REQUESTS = {
    "ovos.wallpaper.manager.get.wallpaper", "ovos.wallpaper.manager.get.auto.rotation",
    "ovos.wallpaper.manager.enable.auto.rotation", "ovos.wallpaper.manager.disable.auto.rotation",
    "ovos.wallpaper.manager.get.active.provider", "ovos.wallpaper.manager.set.active.provider",
    "ovos.wallpaper.manager.get.provider.config", "ovos.wallpaper.manager.set.provider.config",
    "ovos.wallpaper.manager.get.registered.providers", "ovos.wallpaper.manager.set.wallpaper",
    "ovos.shell.get.menuLabels.status", "ovos.shell.set.menuLabels",
    "ovos.shell.gui.color.scheme.generate", "ovos.theme.get",
    "ovos.phal.configuration.provider.list.groups", "ovos.phal.configuration.provider.get",
    "ovos.phal.configuration.provider.set",
    "system.factory.reset", "system.ssh.enable", "system.ssh.disable",
    "ovos.phal.nm.scan", "ovos.phal.nm.connect", "ovos.phal.nm.connect.open.network",
    "ovos.phal.nm.disconnect", "mycroft.device.settings",
}
# every GUI event that a settings page sends with triggerGuiEvent or a list entry
GUI_EVENTS = {
    "mycroft.device.settings", "mycroft.device.settings.wifi", "mycroft.device.settings.homescreen",
    "mycroft.device.settings.customize", "mycroft.device.settings.display",
    "mycroft.device.settings.ssh", "mycroft.device.settings.developer",
    "mycroft.device.settings.factory", "mycroft.device.settings.about.page",
    "mycroft.device.settings.create.theme", "mycroft.device.settings.wallpapers",
    "mycroft.device.show.idle", "mycroft.device.set.idle",
    "speaker.extension.display.set.auto.dim", "speaker.extension.display.set.auto.nightmode",
}


@pytest.fixture(autouse=True)
def xdg(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setattr("ovos_phal_plugin_qt5_gui_compat.config_ui.ConfigUIManager.build_settings_meta",
                        lambda self: self.settings_meta.update(settings=[]))
    return tmp_path


class Recorder:
    def __init__(self, config=None):
        self.bus = FakeBus()
        self.seen = []
        self.shown = []
        self.bus.on("message", lambda m: self.seen.append(json.loads(m) if isinstance(m, str) else m.serialize()))
        self.bus.on("gui.page.show", lambda m: self.shown.append(self.settings.gui["state"]))
        self.settings = DeviceSettings(self.bus, config or {})

    def types(self):
        return [m["type"] if isinstance(m, dict) else json.loads(m)["type"] for m in self.seen]

    def gui_event(self, event, data=None):
        self.bus.emit(Message(f"{SKILL_ID}.{event}", data or {}))


def test_settings_button_shows_the_companion_settings_list():
    r = Recorder()
    r.bus.emit(Message("mycroft.device.settings"))
    assert r.shown == ["settings/settingspage"]


@pytest.mark.parametrize("event,page", [
    ("mycroft.device.settings.customize", "settings/customize_settings"),
    ("mycroft.device.settings.create.theme", "settings/customize_theme"),
    ("mycroft.device.settings.ssh", "settings/ssh_settings"),
    ("mycroft.device.settings.developer", "settings/developer_settings"),
    ("mycroft.device.settings.factory", "settings/factory_settings"),
    ("mycroft.device.settings.wallpapers", "settings/wallpaper_settings"),
    ("mycroft.device.settings.display", "settings/display_settings"),
    ("mycroft.device.settings.about.page", "settings/about_page"),
    ("mycroft.device.settings.wifi", "settings/wifi_settings"),
])
def test_each_list_entry_shows_its_page(event, page):
    r = Recorder()
    r.gui_event(event)
    assert r.shown == [page]
    assert os.path.isfile(os.path.join(GUI_DIR, page + ".qml"))


def test_theme_editor_writes_the_scheme_where_ovos_shell_reads_it(xdg):
    r = Recorder()
    r.bus.emit(Message("ovos.shell.gui.color.scheme.generate", {
        "theme_name": "My Theme", "primaryColor": "#101010",
        "secondaryColor": "#22a7f0", "textColor": "#ffffff"}))
    path = xdg / "data" / "OVOS" / "ColorSchemes" / "my_theme.json"
    assert json.loads(path.read_text()) == {"name": "My Theme", "primaryColor": "#101010",
                                            "secondaryColor": "#22a7f0", "textColor": "#ffffff"}
    done = [m for m in r.seen if m["type"] == "ovos.shell.gui.color.scheme.generated"]
    assert done[0]["data"] == {"theme_name": "My Theme", "theme_path": str(path.parent)}


def test_incomplete_scheme_writes_nothing(xdg):
    r = Recorder()
    r.bus.emit(Message("ovos.shell.gui.color.scheme.generate", {"theme_name": "x", "primaryColor": "#000000"}))
    assert not (xdg / "data" / "OVOS").exists()


def test_theme_get_returns_the_color_scheme_group_of_ovostheme(xdg):
    (xdg / "config").mkdir()
    (xdg / "config" / "OvosTheme").write_text(
        "[SelectedScheme]\nname=Ruby Color Scheme\npath=/usr/share/OVOS/ColorSchemes/ruby_scheme.json\n\n"
        "[ColorScheme]\nname=Ruby Color Scheme\nprimaryColor=#313131\nsecondaryColor=#c62828\n"
        "textColor=#ffffff\ntheme=dark\n")
    r = Recorder()
    r.bus.emit(Message("ovos.theme.get"))
    reply = [m for m in r.seen if m["type"] == "ovos.theme.get.response"]
    assert reply[0]["data"] == {"name": "Ruby Color Scheme", "primaryColor": "#313131",
                                "secondaryColor": "#c62828", "textColor": "#ffffff"}


def test_brightness_get_and_sync():
    r = Recorder({"default_brightness": 80})
    r.bus.emit(Message("phal.brightness.control.get"))
    assert [m["data"] for m in r.seen if m["type"] == "phal.brightness.control.get.response"] == [{"brightness": 80}]
    r.bus.emit(Message("phal.brightness.control.sync", {"brightness": 35}))
    r.bus.emit(Message("phal.brightness.control.get"))
    assert [m["data"] for m in r.seen if m["type"] == "phal.brightness.control.get.response"][-1] == {"brightness": 35}


def test_auto_dim_lowers_the_brightness(monkeypatch):
    monkeypatch.setattr("ovos_phal_plugin_qt5_gui_compat.brightness.update_config", lambda k, v: None)
    r = Recorder({"auto_dim": True, "low_brightness": 20})
    r.settings.bright.handle_dim_screen()
    dims = [m["data"] for m in r.seen if m["type"] == "phal.brightness.control.auto.dim.update"]
    assert dims == [{"brightness": 20}]


def test_suntimes_come_from_config():
    r = Recorder({"sunrise_time": "07:15", "sunset_time": "19:45"})
    sunrise, sunset = r.settings.bright.get_suntimes()
    assert (sunrise.hour, sunrise.minute, sunset.hour, sunset.minute) == (7, 15, 19, 45)


def test_about_page_lists_system_and_package_rows(monkeypatch):
    monkeypatch.setattr("socket.gethostname", lambda: "mark2")
    r = Recorder()
    r.gui_event("mycroft.device.settings.about.page")
    rows = {d["display_key"]: d["display_value"] for d in r.settings.gui["system_info"]["display_list"]}
    assert rows["Hostname"] == "mark2"
    assert rows["ovos-bus-client"] == __import__("importlib.metadata").metadata.version("ovos-bus-client")
    r.bus.emit(Message("ovos.phal.nm.get.info.response",
                       {"ssid": None, "signal": None, "interfaces": {"eth0": "10.0.0.9"}}))
    rows = {d["display_key"]: d["display_value"] for d in r.settings.gui["system_info"]["display_list"]}
    assert rows["Local Address"] == "10.0.0.9"


def test_homescreen_selection_sets_the_active_homescreen():
    r = Recorder()
    r.gui_event("mycroft.device.set.idle", {"selected": "ovos-skill-homescreen.openvoiceos"})
    sent = [m["data"] for m in r.seen if m["type"] == "homescreen.manager.set_active"]
    assert sent == [{"id": "ovos-skill-homescreen.openvoiceos"}]


def test_wifi_button_shows_the_wifi_page_and_asks_for_a_scan():
    r = Recorder()
    r.bus.emit(Message("ovos.phal.wifi.plugin.user.activated"))
    assert r.shown == ["settings/wifi_settings"]
    assert "ovos.phal.nm.scan" in r.types()


def test_scan_result_fills_the_network_list():
    r = Recorder()
    r.bus.emit(Message("ovos.phal.nm.scan.complete", {"networks": [
        {"ssid": "home", "security": "WPA2"}, {"ssid": "cafe", "security": ""},
        {"ssid": "home", "security": "WPA2"}, {"ssid": "", "security": "WPA2"}]}))
    assert r.settings.gui["networks"] == [{"ssid": "home", "secured": True},
                                          {"ssid": "cafe", "secured": False}]


def test_connection_results_update_the_wifi_page():
    r = Recorder()
    r.bus.emit(Message("ovos.phal.nm.connection.failure", {"errorCode": 1, "errorMessage": "Connection Failed"}))
    assert r.settings.gui["wifi_status"] == "Connection Failed"
    r.bus.emit(Message("ovos.phal.nm.disconnection.successful", {"connection_name": "home"}))
    assert (r.settings.gui["ssid"], r.settings.gui["wifi_status"]) == ("", "Disconnected from home")


def test_package_versions_are_sorted_ovos_packages():
    names = [n for n, _ in package_versions()]
    assert names == sorted(names)
    assert all(re.match(r"(ovos|hivemind|mycroft)", n) for n in names)


def qml_sources():
    for root, _, files in os.walk(GUI_DIR):
        for name in files:
            if name.endswith(".qml"):
                with open(os.path.join(root, name)) as f:
                    yield f.read()


def test_every_request_and_gui_event_is_listed():
    requests, events = set(), set()
    for src in qml_sources():
        requests.update(re.findall(r'sendRequest\("([^"]+)"', src))
        events.update(re.findall(r'triggerGuiEvent\("([^"]+)"', src))
        events.update(e for e in re.findall(r'settingEvent: "([^"]*)"', src) if e)
        requests.update(e for e in re.findall(r'settingRequest: "([^"]*)"', src) if e)
    assert requests - {"system.reboot", "system.shutdown"} == REQUESTS
    assert {"system.reboot", "system.shutdown"} <= requests
    assert events == GUI_EVENTS


def test_every_gui_event_has_a_handler():
    r = Recorder()
    for event in GUI_EVENTS:
        assert r.bus.ee.listeners(f"{SKILL_ID}.{event}"), event
