"""The GUI service of the satellite.

A satellite has no ovos-gui: the skills run on the server. ovos-gui runs here on
the satellite's internal bus, so the GUI is local to the satellite. Only the OCP
search queries go to the server.
"""
from hivemind_bus_client import HiveMessageBusClient
from ovos_bus_client.message import Message
from ovos_plugin_manager.skills import find_skill_plugins
from ovos_utils.log import LOG


class LocalGUIBus:
    """The bus ovos-gui runs on: the internal bus, plus the OCP search queries to the server."""
    TO_SERVER = {"ovos.common_play.search", "ovos.common_play.play_search",
                 "ovos.common_play.skills.get"}

    def __init__(self, hive: HiveMessageBusClient):
        self.hive = hive
        self.internal = hive.internal_bus

    def emit(self, message):
        self.internal.emit(message)
        if message.msg_type in self.TO_SERVER:
            self.hive.emit(message)

    def __getattr__(self, name):
        return getattr(self.internal, name)


def start_gui_service(gui_bus: LocalGUIBus):
    """ovos-gui 1.5 serves the GUI protocol for the Qt5 client on port 18181."""
    from ovos_gui.extensions import ExtensionsManager
    from ovos_gui.namespace import NamespaceManager
    ExtensionsManager("EXTENSION_SERVICE", gui_bus)
    NamespaceManager(gui_bus)


def answer_alive_checks(hive: HiveMessageBusClient):
    """The GUI clients keep their splash screen until these are answered.

    The skills are ready when the HiveMind connection is up. Returns a function
    that sends both answers, for a client that connects."""
    def answer(msg_type):
        connected = hive.connected_event.is_set()
        status = True if msg_type == "mycroft.gui_service.is_alive" else connected
        hive.internal_bus.emit(Message(f"{msg_type}.response", {"status": status}))
        # ovos-shell shows its loading indicator until this arrives
        if connected:
            hive.internal_bus.emit(Message("ovos.shell.status.ok"))

    checks = ("mycroft.gui_service.is_alive", "mycroft.skills.is_alive")
    for msg_type in checks:
        hive.internal_bus.on(msg_type, lambda _, t=msg_type: answer(t))
    return lambda: [answer(t) for t in checks]


def load_idle_skill(bus, skill_id: str):
    """Load the idle display skill in this process, on the satellite's internal bus."""
    skill_class = find_skill_plugins().get(skill_id)
    if skill_class is None:
        LOG.warning(f"idle display skill {skill_id} is not installed")
        return None
    skill = skill_class(bus=bus, skill_id=skill_id)
    # ovos-gui asks to show the idle screen before the skill can answer
    bus.emit(Message("homescreen.manager.show_active"))
    return skill
