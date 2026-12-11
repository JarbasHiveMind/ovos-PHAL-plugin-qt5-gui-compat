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
