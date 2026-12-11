"""The home screen of the satellite.

Ported from ovos-skill-homescreen (Apache-2.0). The page and the namespace are
those of the skill, so ovos-gui (idle_display_skill) and ovos-shell need no
change.
"""
import random
import threading
from os.path import dirname, join
from typing import Dict, List

from ovos_bus_client.apis.gui import GUIInterface
from ovos_bus_client.message import Message
from ovos_config import Configuration
from ovos_spec_tools import standardize_lang
from ovos_date_parser import get_date_strings
from ovos_utils.log import LOG
from ovos_utils.time import now_local

from ovos_phal_plugin_qt5_gui_compat import weather

GUI_DIR = join(dirname(__file__), "gui", "homescreen", "qt5")
SKILL_ID = "ovos-skill-homescreen.openvoiceos"
NAME = "OVOSHomescreen"
TIME_SECONDS = 10
WEATHER_SECONDS = 900


class Homescreen:
    def __init__(self, bus, config=None):
        self.bus = bus
        self.config = config or {}
        self.gui = GUIInterface(skill_id=SKILL_ID, bus=bus, ui_directories={"qt5": GUI_DIR})
        self.notifications = []
        self.wallpaper_path = None
        self.wallpaper = None
        self.media_state = None
        # "skill_id": {"lang-code": ["utterance"]}
        self.skill_examples: Dict[str, Dict[str, List[str]]] = {}
        # "skill_id": {"icon": "xx.png", "event": "emit.this.bus.event", "name": "app name"}
        self.apps: Dict[str, Dict[str, str]] = {}
        self.stopped = threading.Event()

        self.handlers = {
            "homescreen.manager.reload.list": self.register,
            "homescreen.manager.activate.display": self.handle_activate,
            "homescreen.register.examples": self.handle_register_examples,
            "homescreen.register.app": self.handle_register_app,
            "detach_skill": self.handle_detach_skill,
            "homescreen.wallpaper.set": self.handle_set_wallpaper,
            "ovos.notification.update_counter": self.handle_notification_counter,
            "ovos.notification.update_storage_model": self.handle_notification_model,
            "ovos.widgets.timer.update": self.handle_timer_widget,
            "ovos.widgets.timer.display": self.handle_timer_widget,
            "ovos.widgets.timer.remove": self.handle_timer_widget,
            "ovos.widgets.alarm.update": self.handle_alarm_widget,
            "ovos.widgets.alarm.display": self.handle_alarm_widget,
            "ovos.widgets.alarm.remove": self.handle_alarm_widget,
            weather.RESPONSE: self.handle_weather,
            "gui.player.media.service.sync.status": self.handle_media_state,
            "ovos.common_play.track_info.response": self.handle_track_info,
            "mycroft.network.connected": lambda m: self.set_connectivity("network"),
            "mycroft.internet.connected": lambda m: self.set_connectivity("online"),
            "enclosure.notify.no_internet": lambda m: self.set_connectivity("offline"),
        }
        for msg_type, handler in self.handlers.items():
            bus.on(msg_type, handler)
        self.gui.register_handler("homescreen.swipe.change.wallpaper", self.handle_swipe_wallpaper)

        self.register()
        # the wallpaper manager answers with homescreen.wallpaper.set
        bus.emit(Message("homescreen.metadata.get"))
        bus.emit(Message("mycroft.device.show.idle"))
        self.thread = threading.Thread(target=self.refresh_loop, daemon=True)
        self.thread.start()

    def register(self, message=None):
        self.bus.emit(Message("homescreen.manager.add", {"name": NAME, "id": SKILL_ID}))

    def handle_activate(self, message):
        if message.data["homescreen_id"] == SKILL_ID:
            self.show()

    def show(self):
        self.gui["wallpaper_path"] = self.wallpaper_path
        self.gui["selected_wallpaper"] = self.wallpaper
        self.gui["notification"] = {}
        self.gui["notification_model"] = self.notifications
        self.gui["system_connectivity"] = "offline"
        self.gui["persistent_menu_hint"] = self.config.get("persistent_menu_hint", False)
        self.update_apps()
        self.update_time()
        self.request_weather()
        self.update_examples()
        config = Configuration()
        self.gui["rtl_mode"] = 1 if config.get("rtl", False) else 0
        self.gui["dateFormat"] = config.get("date_format") or "DMY"
        self.gui.show_page("idle")
        self.bus.emit(Message("ovos.homescreen.displayed"))

    def refresh_loop(self):
        ticks = 0
        while not self.stopped.wait(TIME_SECONDS):
            ticks += 1
            self.update_time()
            if ticks % (WEATHER_SECONDS // TIME_SECONDS) == 0:
                self.request_weather()
                self.update_examples()

    def update_time(self):
        config = Configuration()
        strings = get_date_strings(dt=now_local(),
                                   date_format=config.get("date_format", "DMY"),
                                   time_format=config.get("time_format", "full"),
                                   lang=config.get("lang", "en-US"))
        for key in ("time", "date", "weekday", "day", "month", "year"):
            self.gui[f"{key}_string"] = strings.get(f"{key}_string")

    def request_weather(self):
        self.bus.emit(Message(weather.REQUEST))

    def handle_weather(self, message):
        report = message.data.get("report")
        self.gui["weather_api_enabled"] = bool(report)
        if report:
            self.gui["weather_code"] = report.get("weather_code")
            self.gui["weather_temp"] = report.get("weather_temp")

    def set_connectivity(self, state):
        self.gui["system_connectivity"] = state

    # skills register their examples and apps
    def handle_register_examples(self, message):
        lang = standardize_lang(message.data["lang"])
        skill_id = message.data["skill_id"]
        self.skill_examples.setdefault(skill_id, {})[lang] = message.data["utterances"]
        LOG.info(f"Registered utterance examples from: {skill_id}")
        self.update_examples()

    def handle_register_app(self, message):
        data = message.data
        self.apps[data["skill_id"]] = {"icon": data["icon"], "event": data["event"], "name": data["name"]}
        LOG.info(f"Registered homescreen app from: {data['skill_id']}")
        self.update_apps()

    def handle_detach_skill(self, message):
        self.skill_examples.pop(message.data["skill_id"], None)
        self.apps.pop(message.data["skill_id"], None)

    def update_apps(self):
        apps = [{"name": a["name"], "thumbnail": a["icon"], "action": a["event"]}
                for a in dict(self.apps).values()]
        self.gui["applications_model"] = apps
        self.gui["apps_enabled"] = bool(apps)

    def update_examples(self):
        examples = []
        enabled = self.config.get("examples_enabled", False)
        if enabled:
            lang = standardize_lang(Configuration().get("lang", "en-US"))
            for data in dict(self.skill_examples).values():
                examples += data.get(lang, [])
        examples = [e for e in examples if e.strip()]
        if examples:
            if self.config.get("randomize_examples", True):
                random.shuffle(examples)
            self.gui["skill_examples"] = {"examples": examples}
        self.gui["skill_info_enabled"] = bool(examples)
        self.gui["skill_info_prefix"] = self.config.get("examples_prefix", False)

    # wallpaper, with the API of the PHAL wallpaper manager
    def handle_set_wallpaper(self, message):
        self.wallpaper_path, self.wallpaper = message.data["url"].rsplit("/", 1)
        self.wallpaper_path += "/"
        self.gui["wallpaper_path"] = self.wallpaper_path
        self.gui["selected_wallpaper"] = self.wallpaper

    def handle_swipe_wallpaper(self, message):
        self.bus.emit(Message("ovos.wallpaper.manager.change.wallpaper"))

    # notifications
    def handle_notification_counter(self, message):
        self.gui["notifcation_counter"] = message.data.get("notification_counter", "")
        self.bus.emit(Message("ovos.notification.api.request.storage.model"))

    def handle_notification_model(self, message):
        self.notifications = message.data.get("notification_model", "")
        self.gui["notification_model"] = self.notifications

    # widgets
    def handle_timer_widget(self, message):
        self.gui.send_event("ovos.timer.widget.manager.update", message.data.get("widget", {}))

    def handle_alarm_widget(self, message):
        self.gui.send_event("ovos.alarm.widget.manager.update", message.data.get("widget", {}))

    # the media widget replaces the examples bar
    def handle_media_state(self, message):
        state = {1: "playing", 0: "stopped", 2: "paused"}.get(message.data.get("state"))
        if state is None:
            return
        self.media_state = state
        if state != "stopped":
            self.bus.emit(Message("ovos.common_play.track_info"))
        self.gui.send_event("ovos.media.widget.manager.update",
                            {"enabled": state != "stopped", "widget": {}, "state": state})

    def handle_track_info(self, message):
        self.gui.send_event("ovos.media.widget.manager.update",
                            {"enabled": True, "widget": message.data, "state": self.media_state})

    def shutdown(self):
        self.stopped.set()
        for msg_type, handler in self.handlers.items():
            self.bus.remove(msg_type, handler)
