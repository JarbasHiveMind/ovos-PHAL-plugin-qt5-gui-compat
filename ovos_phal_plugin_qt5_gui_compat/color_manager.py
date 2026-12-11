# Copyright OpenVoiceOS contributors.
# Absorbed from OpenVoiceOS/ovos-gui-plugin-shell-companion (Apache-2.0).
# Licensed under the Apache License, Version 2.0; see LICENSE and NOTICE.
"""The color schemes of ovos-shell.

ovos-shell lists the schemes in <XDG data>/OVOS/ColorSchemes/*.json (and in
/usr/share and /usr/local/share), and writes the selected one to the KConfig
file OvosTheme in <XDG config>. This module writes the schemes that the theme
editor makes, and reports the selected scheme.
"""
import configparser
import json
import os
from os.path import join

from ovos_bus_client.message import Message
from ovos_utils.log import LOG
from ovos_utils.xdg_utils import xdg_config_home, xdg_data_home

SCHEME_KEYS = ("primaryColor", "secondaryColor", "textColor")


class ColorManager:
    def __init__(self, bus):
        self.bus = bus
        self.theme_path = join(xdg_data_home(), "OVOS", "ColorSchemes")
        self.bus.on("ovos.shell.gui.color.scheme.generate", self.generate_theme)
        self.bus.on("ovos.theme.get", self.provide_theme)

    def generate_theme(self, message):
        data = message.data
        if "theme_name" not in data or any(k not in data for k in SCHEME_KEYS):
            return
        theme_name = data["theme_name"]
        os.makedirs(self.theme_path, exist_ok=True)
        file_name = theme_name.replace(" ", "_").lower() + ".json"
        scheme = {"name": theme_name, **{k: data[k] for k in SCHEME_KEYS}}
        with open(join(self.theme_path, file_name), "w") as f:
            json.dump(scheme, f, indent=1)
        LOG.info(f"wrote color scheme {theme_name}")
        self.bus.emit(Message("ovos.shell.gui.color.scheme.generated",
                              {"theme_name": theme_name, "theme_path": self.theme_path}))

    def provide_theme(self, message):
        theme = configparser.ConfigParser(interpolation=None, strict=False)
        theme.optionxform = str
        theme.read([join("/etc/xdg", "OvosTheme"), join(xdg_config_home(), "OvosTheme")])
        if theme.has_section("ColorScheme"):
            scheme = theme["ColorScheme"]
            self.bus.emit(message.response({k: scheme.get(k, "") for k in ("name",) + SCHEME_KEYS}))
