import json

from ovos_bus_client.message import Message
from ovos_utils.fakebus import FakeBus

from ovos_phal_plugin_qt5_gui_compat.hivemind import LocalGUIBus, answer_alive_checks
from ovos_phal_plugin_qt5_gui_compat.relay import LEGACY_NAMES


class FakeHive:
    def __init__(self):
        self.internal_bus = FakeBus()
        self.sent = []
        self.connected_event = type("E", (), {"is_set": lambda self: True})()

    def emit(self, message):
        self.sent.append(message.msg_type)

    def on(self, msg_type, handler):
        self.internal_bus.on(msg_type, handler)


def test_legacy_name_of_record_end():
    assert LEGACY_NAMES["ovos.listener.record.ended"] == "recognizer_loop:record_end"
    assert LEGACY_NAMES["ovos.listener.record.started"] == "recognizer_loop:record_begin"


def test_gui_messages_stay_local_and_search_goes_to_server():
    hive = FakeHive()
    local = []
    hive.internal_bus.on("message", lambda m: local.append(json.loads(m)["type"]))
    bus = LocalGUIBus(hive)
    for t in ("gui.page_interaction", "homescreen.manager.activate.display",
              "ovos.common_play.search"):
        bus.emit(Message(t))
    assert local == ["gui.page_interaction", "homescreen.manager.activate.display",
                     "ovos.common_play.search"]
    assert hive.sent == ["ovos.common_play.search"]


def test_alive_checks_are_answered_true():
    hive = FakeHive()
    answers = {}
    for t in ("mycroft.gui_service.is_alive.response", "mycroft.skills.is_alive.response"):
        hive.internal_bus.on(t, lambda m, t=t: answers.__setitem__(t, m.data["status"]))
    answer_alive_checks(hive)()
    assert answers == {"mycroft.gui_service.is_alive.response": True,
                       "mycroft.skills.is_alive.response": True}


def test_search_from_a_gui_client_reaches_the_server(monkeypatch):
    import socket
    import time
    from websocket import create_connection
    from ovos_phal_plugin_qt5_gui_compat.relay import start_relay
    import ovos_phal_plugin_qt5_gui_compat.relay as relay

    hive = FakeHive()
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        monkeypatch.setattr(relay, "PORT", s.getsockname()[1])
    import ovos_phal_plugin_qt5_gui_compat as plugin
    monkeypatch.setattr(plugin.hivemind, "start_gui_service", lambda gui_bus: None)
    monkeypatch.setattr(plugin, "Homescreen", lambda bus, config: type("H", (), {"shutdown": lambda self: None})())
    monkeypatch.setattr(plugin, "EventScheduler",
                        lambda bus, schedule_file: type("S", (), {"shutdown": lambda self: None})())
    gui = plugin.Qt5GUICompatPlugin(bus=hive, config={})
    stop = gui.stop_relay
    try:
        ws = create_connection(f"ws://127.0.0.1:{relay.PORT}/core", timeout=3)
        for t in ("ovos.common_play.search", "gui.page_interaction"):
            ws.send(Message(t).serialize())
        deadline = time.time() + 3
        while len(hive.sent) < 1 and time.time() < deadline:
            time.sleep(0.05)
        time.sleep(0.2)
        assert hive.sent == ["ovos.common_play.search"]
    finally:
        stop()


def test_relay_refuses_an_address_in_use(monkeypatch):
    import socket
    import pytest
    import ovos_phal_plugin_qt5_gui_compat.relay as relay

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); s.listen()
        monkeypatch.setattr(relay, "PORT", s.getsockname()[1])
        with pytest.raises(OSError):
            relay.start_relay(FakeBus(), "127.0.0.1")


def test_shell_status_ok_only_when_connected():
    hive = FakeHive()
    seen = []
    hive.internal_bus.on("ovos.shell.status.ok", lambda m: seen.append(m))
    answer_alive_checks(hive)()
    assert len(seen) == 2
    hive.connected_event = type("E", (), {"is_set": lambda self: False})()
    seen.clear()
    answer_alive_checks(hive)()
    assert seen == []


def test_stop_at_once_frees_the_port(monkeypatch):
    import socket
    import time
    import ovos_phal_plugin_qt5_gui_compat.relay as relay

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        monkeypatch.setattr(relay, "PORT", s.getsockname()[1])
    relay.start_relay(FakeBus(), "127.0.0.1")()
    time.sleep(0.5)
    with socket.socket() as s:
        s.bind(("127.0.0.1", relay.PORT))


# --- home screen weather ---------------------------------------------------
import io
import threading

import pytest

from ovos_phal_plugin_qt5_gui_compat import weather

LOCATION = {"location": {"coordinate": {"latitude": 38.7, "longitude": -9.1},
                         "timezone": {"code": "Europe/Lisbon"}}}
OPEN_METEO = {"current": {"temperature_2m": 14.2, "weather_code": 61, "is_day": 1},
              "daily": {"temperature_2m_max": [17.5], "temperature_2m_min": [9.0]}}


@pytest.fixture
def http(monkeypatch):
    calls = []
    state = {"body": OPEN_METEO, "unit": "metric", "error": None}

    def urlopen(url, timeout):
        calls.append((url, timeout))
        if state["error"]:
            raise state["error"]
        return io.BytesIO(json.dumps(state["body"]).encode())

    monkeypatch.setattr(weather, "urlopen", urlopen)
    monkeypatch.setattr(weather, "Configuration",
                        lambda: {**LOCATION, "system_unit": state["unit"]})
    state["calls"] = calls
    return state


def ask(bus):
    answers = []
    bus.on(weather.RESPONSE, answers.append)
    return answers


def test_report_for_open_meteo_answer(http):
    bus = FakeBus()
    answers = ask(bus)
    HomescreenWeather = weather.HomescreenWeather(bus)
    HomescreenWeather.answer(Message(weather.REQUEST))
    assert [m.data for m in answers] == [{"report": {
        "weather_temp": 14.2, "high_temperature": 17.5, "low_temperature": 9.0,
        "weather_code": 3, "condition_category": "rain",
        "condition_description": "rain", "system_unit": "metric"}}]
    url, timeout = http["calls"][0]
    assert timeout == weather.TIMEOUT_SECONDS
    assert url == ("https://api.open-meteo.com/v1/forecast?latitude=38.7&longitude=-9.1"
                   "&timezone=Europe%2FLisbon&current=temperature_2m%2Cweather_code%2Cis_day"
                   "&daily=temperature_2m_max%2Ctemperature_2m_min&forecast_days=1"
                   "&temperature_unit=celsius")


@pytest.mark.parametrize("wmo, category, code", [
    (0, "clear", 0), (1, "clear", 0), (2, "clouds", 1), (3, "clouds", 1),
    (45, "fog", 7), (48, "fog", 7), (53, "rain", 3), (67, "rain", 3),
    (73, "snow", 6), (77, "snow", 6), (81, "rain", 3), (85, "snow", 6),
    (95, "thunderstorm", 5), (99, "thunderstorm", 5)])
def test_wmo_code_maps_like_the_weather_skill(http, wmo, category, code):
    http["body"] = {**OPEN_METEO, "current": {**OPEN_METEO["current"], "weather_code": wmo}}
    report = weather.fetch_report()
    assert (report["condition_category"], report["weather_code"]) == (category, code)


def test_imperial_unit(http):
    http["unit"] = "imperial"
    report = weather.fetch_report()
    assert report["system_unit"] == "imperial"
    assert "temperature_unit=fahrenheit" in http["calls"][0][0]


def test_answer_is_cached(http):
    bus = FakeBus()
    answers = ask(bus)
    hs = weather.HomescreenWeather(bus)
    hs.answer(Message(weather.REQUEST))
    hs.answer(Message(weather.REQUEST))
    assert len(http["calls"]) == 1
    assert len(answers) == 2


def test_failure_answers_without_report(http):
    http["error"] = OSError("no network")
    bus = FakeBus()
    answers = ask(bus)
    weather.HomescreenWeather(bus).answer(Message(weather.REQUEST))
    assert [m.data for m in answers] == [{"report": None}]


def test_request_on_the_bus_is_answered_off_the_bus_thread(http):
    bus = FakeBus()
    done = threading.Event()
    answers = []
    bus.on(weather.RESPONSE, lambda m: (answers.append(m), done.set()))
    weather.HomescreenWeather(bus)
    bus.emit(Message(weather.REQUEST))
    assert done.wait(5)
    assert answers[0].data["report"]["weather_temp"] == 14.2
