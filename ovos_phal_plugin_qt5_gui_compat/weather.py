"""Answer the weather request of the home screen without a weather skill.

ovos-skill-homescreen asks for the weather on this message, and
ovos-skill-weather normally answers it. A satellite runs no weather skill, so
this module answers with the current weather of Open-Meteo.
"""
import json
import threading
import time
from urllib.parse import urlencode
from urllib.request import urlopen

from ovos_bus_client.message import Message
from ovos_config import Configuration
from ovos_utils.log import LOG

REQUEST = "skill-ovos-weather.openvoiceos.weather.request"
RESPONSE = "skill-ovos-weather.openvoiceos.weather.response"
URL = "https://api.open-meteo.com/v1/forecast"
CACHE_SECONDS = 600
TIMEOUT_SECONDS = 10

# From OpenVoiceOS/ovos-skill-weather weather_helpers/weather.py
# (WeatherCondition and ICON_CODE_MAP): the WMO code gives a category, and the
# category gives the icon code that the home screen shows.
# category: (weather_code, condition_description)
CATEGORIES = {
    "clear": (0, "clear sky"),
    "clouds": (1, "cloudy"),
    "fog": (7, "fog"),
    "rain": (3, "rain"),
    "snow": (6, "snow"),
    "thunderstorm": (5, "thunderstorm"),
}


def wmo_category(wmo_code):
    """The condition category of a WMO code, or None when the skill has none."""
    if wmo_code <= 1:
        return "clear"
    if 2 <= wmo_code <= 3:
        return "clouds"
    if 45 <= wmo_code <= 48:
        return "fog"
    if 51 <= wmo_code <= 67:
        return "rain"
    if 71 <= wmo_code <= 77 or 85 <= wmo_code <= 86:
        return "snow"
    if 80 <= wmo_code <= 84:
        return "rain"
    if 95 <= wmo_code <= 99:
        return "thunderstorm"
    return None


def build_report(data, system_unit):
    """The report of the weather skill API, from an Open-Meteo answer."""
    category = wmo_category(int(data["current"]["weather_code"]))
    code, description = CATEGORIES[category]
    return {
        "weather_temp": data["current"]["temperature_2m"],
        "high_temperature": data["daily"]["temperature_2m_max"][0],
        "low_temperature": data["daily"]["temperature_2m_min"][0],
        "weather_code": code,
        "condition_category": category,
        "condition_description": description,
        "system_unit": system_unit,
    }


def fetch_report():
    """Ask Open-Meteo for the weather at the configured location."""
    config = Configuration()
    location = config["location"]
    system_unit = "imperial" if config.get("system_unit") == "imperial" else "metric"
    query = urlencode({
        "latitude": location["coordinate"]["latitude"],
        "longitude": location["coordinate"]["longitude"],
        "timezone": location["timezone"]["code"],
        "current": "temperature_2m,weather_code,is_day",
        "daily": "temperature_2m_max,temperature_2m_min",
        "forecast_days": 1,
        "temperature_unit": "fahrenheit" if system_unit == "imperial" else "celsius",
    })
    with urlopen(f"{URL}?{query}", timeout=TIMEOUT_SECONDS) as answer:
        return build_report(json.load(answer), system_unit)


class HomescreenWeather:
    def __init__(self, bus):
        self.bus = bus
        self.report = None
        self.fetched_at = 0.0
        self.lock = threading.Lock()
        bus.on(REQUEST, self.handle_request)

    def handle_request(self, message):
        # the bus thread must not wait for the network
        threading.Thread(target=self.answer, args=(message,), daemon=True).start()

    def answer(self, message):
        with self.lock:
            if time.monotonic() - self.fetched_at > CACHE_SECONDS or self.report is None:
                try:
                    self.report = fetch_report()
                    self.fetched_at = time.monotonic()
                except Exception:
                    LOG.exception("Could not get the weather for the home screen")
                    self.report = None
            report = self.report
        self.bus.emit(Message(RESPONSE, {"report": report}, message.context))

    def shutdown(self):
        self.bus.remove(REQUEST, self.handle_request)
