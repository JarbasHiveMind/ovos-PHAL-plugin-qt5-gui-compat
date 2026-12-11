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
    monkeypatch.setattr(plugin.hivemind, "load_idle_skill", lambda bus, skill_id: None)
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
