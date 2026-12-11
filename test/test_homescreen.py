from ovos_bus_client.message import Message
from ovos_utils.fakebus import FakeBus

from ovos_phal_plugin_qt5_gui_compat import weather
from ovos_phal_plugin_qt5_gui_compat.homescreen import Homescreen, SKILL_ID


class Rig:
    def __init__(self, config=None):
        self.bus = FakeBus()
        self.sent = []
        self.shown = []
        self.events = []
        self.bus.on("message", lambda m: self.sent.append(__import__("json").loads(m)))
        self.bus.on("gui.page.show", lambda m: self.shown.append(m.data["page_names"]))
        self.bus.on("gui.event.send", lambda m: self.events.append((m.data["event_name"], m.data["params"])))
        self.home = Homescreen(self.bus, config)
        self.home.stopped.set()
        self.bus.on("homescreen.manager.add", lambda m: None)

    def types(self):
        return [m["type"] for m in self.sent]

    def gui(self, key):
        return self.home.gui[key]


def test_registers_as_the_homescreen_and_announces_itself():
    r = Rig()
    add = [m for m in r.sent if m["type"] == "homescreen.manager.add"]
    assert add[0]["data"] == {"name": "OVOSHomescreen", "id": "ovos-skill-homescreen.openvoiceos"}
    assert "homescreen.metadata.get" in r.types()
    assert "mycroft.device.show.idle" in r.types()


def test_reload_list_registers_again():
    r = Rig()
    r.sent.clear()
    r.bus.emit(Message("homescreen.manager.reload.list"))
    assert "homescreen.manager.add" in r.types()


def test_activation_shows_the_idle_page_with_data():
    r = Rig()
    r.bus.emit(Message("homescreen.manager.activate.display", {"homescreen_id": "other"}))
    assert r.shown == []
    r.bus.emit(Message("homescreen.manager.activate.display", {"homescreen_id": SKILL_ID}))
    assert r.shown == [["idle"]]
    assert r.gui("system_connectivity") == "offline"
    assert r.gui("time_string")
    assert "ovos.homescreen.displayed" in r.types()
    assert weather.REQUEST in r.types()


def test_time_strings_follow_the_clock(monkeypatch):
    import datetime
    monkeypatch.setattr("ovos_phal_plugin_qt5_gui_compat.homescreen.now_local",
                        lambda: datetime.datetime(2026, 12, 11, 9, 5))
    r = Rig()
    r.home.update_time()
    assert r.gui("year_string") == "2026"
    assert r.gui("day_string") == "11"


def test_weather_response_sets_code_and_temperature():
    r = Rig()
    r.bus.emit(Message(weather.RESPONSE, {"report": {"weather_code": 3, "weather_temp": 17.5}}))
    assert (r.gui("weather_api_enabled"), r.gui("weather_code"), r.gui("weather_temp")) == (True, 3, 17.5)
    r.bus.emit(Message(weather.RESPONSE, {"report": None}))
    assert r.gui("weather_api_enabled") is False


def test_connectivity_messages():
    r = Rig()
    for msg, state in (("mycroft.network.connected", "network"), ("mycroft.internet.connected", "online"),
                       ("enclosure.notify.no_internet", "offline")):
        r.bus.emit(Message(msg))
        assert r.gui("system_connectivity") == state


def test_apps_register_and_detach():
    r = Rig()
    r.bus.emit(Message("homescreen.register.app", {"skill_id": "s", "icon": "i.png", "event": "e", "name": "n"}))
    assert r.gui("applications_model") == [{"name": "n", "thumbnail": "i.png", "action": "e"}]
    assert r.gui("apps_enabled") is True
    r.bus.emit(Message("detach_skill", {"skill_id": "s"}))
    r.home.update_apps()
    assert r.gui("applications_model") == []


def test_examples_show_only_when_enabled(monkeypatch):
    monkeypatch.setattr("ovos_phal_plugin_qt5_gui_compat.homescreen.Configuration",
                        lambda: {"lang": "en-US"})
    data = {"skill_id": "s", "lang": "en-us", "utterances": ["what time is it", " "]}
    off = Rig()
    off.bus.emit(Message("homescreen.register.examples", data))
    assert off.gui("skill_info_enabled") is False
    on = Rig({"examples_enabled": True, "randomize_examples": False})
    on.bus.emit(Message("homescreen.register.examples", data))
    assert on.gui("skill_examples") == {"examples": ["what time is it"]}
    assert on.gui("skill_info_enabled") is True


def test_wallpaper_set_and_swipe():
    r = Rig()
    r.bus.emit(Message("homescreen.wallpaper.set", {"url": "/home/u/wp/a.png"}))
    assert (r.gui("wallpaper_path"), r.gui("selected_wallpaper")) == ("/home/u/wp/", "a.png")
    r.sent.clear()
    r.bus.emit(Message(f"{SKILL_ID}.homescreen.swipe.change.wallpaper"))
    assert "ovos.wallpaper.manager.change.wallpaper" in r.types()


def test_notifications_counter_asks_for_the_model():
    r = Rig()
    r.bus.emit(Message("ovos.notification.update_counter", {"notification_counter": 2}))
    assert r.gui("notifcation_counter") == 2
    assert "ovos.notification.api.request.storage.model" in r.types()
    r.bus.emit(Message("ovos.notification.update_storage_model", {"notification_model": [{"t": 1}]}))
    assert r.gui("notification_model") == [{"t": 1}]


def test_timer_and_alarm_widgets_reach_the_gui():
    r = Rig()
    r.bus.emit(Message("ovos.widgets.timer.display", {"widget": {"a": 1}}))
    r.bus.emit(Message("ovos.widgets.alarm.update", {"widget": {"b": 2}}))
    assert r.events == [("ovos.timer.widget.manager.update", {"a": 1}),
                        ("ovos.alarm.widget.manager.update", {"b": 2})]


def test_media_widget_follows_the_player():
    r = Rig()
    r.sent.clear()
    r.bus.emit(Message("gui.player.media.service.sync.status", {"state": 1}))
    assert "ovos.common_play.track_info" in r.types()
    r.bus.emit(Message("ovos.common_play.track_info.response", {"title": "t"}))
    r.bus.emit(Message("gui.player.media.service.sync.status", {"state": 0}))
    states = [(d["enabled"], d["state"], d["widget"]) for t, d in r.events if "media" in t]
    assert states == [(True, "playing", {}), (True, "playing", {"title": "t"}), (False, "stopped", {})]
