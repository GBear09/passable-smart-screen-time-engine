"""Constants for Passable Smart Screen Time Engine."""

from __future__ import annotations

DOMAIN = "passable_smart_screen_time_engine"
VERSION = "2.9.0"
STORAGE_KEY = "passable_smart_screen_time_engine"
STORAGE_VERSION = 1

CONF_DEVICES = "devices"
CONF_GLOBAL_RESTRICTIONS = "global_restrictions"
CONF_DEFAULT_DAILY_LIMIT = "default_daily_limit"

DEFAULT_DAILY_LIMIT = 120  # minutes (2 hours)
DEFAULT_TIMER_DURATION = 20  # minutes ("One More Show")

RECURRENCE_WEEKLY = "weekly"
RECURRENCE_BIWEEKLY = "biweekly"

TIMER_MODE_UNLOCK = "unlock"
TIMER_MODE_LOCK = "lock"
TIMER_MODE_WIND_DOWN = "wind_down"
VALID_TIMER_MODES = (
    TIMER_MODE_UNLOCK,
    TIMER_MODE_LOCK,
    TIMER_MODE_WIND_DOWN,
)

REASON_MANUAL = "manual"
REASON_SCHEDULE = "schedule"
REASON_TIMER = "timer"
REASON_DAILY_LIMIT = "daily_limit"
REASON_REST_OF_DAY = "rest_of_day"
REASON_RESTRICTION = "restriction"

DEVICE_CATEGORIES = ("tv", "tablet", "gaming", "network", "other")

DAYS_OF_WEEK = ["sun", "mon", "tue", "wed", "thu", "fri", "sat"]
DAYS_OF_WEEK_FULL = [
    "Sunday",
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
]

DEVICE_TYPE_MEDIA_PLAYER = "media_player"
DEVICE_TYPE_PAUSE_SWITCH = "pause_switch"
DEVICE_TYPE_POWER_SWITCH = "power_switch"
DEVICE_TYPE_NINTENDO_SWITCH = "nintendo_switch"
DEVICE_TYPE_NETWORK_SWITCH = "network_switch"  # Legacy alias for pause_switch
VALID_DEVICE_TYPES = (
    DEVICE_TYPE_MEDIA_PLAYER,
    DEVICE_TYPE_PAUSE_SWITCH,
    DEVICE_TYPE_POWER_SWITCH,
    DEVICE_TYPE_NINTENDO_SWITCH,
    DEVICE_TYPE_NETWORK_SWITCH,
)

NINTENDO_UNLOCK_MODE_SYNC_LIMIT = "sync_limit"
NINTENDO_UNLOCK_MODE_UNLIMITED = "unlimited"
NINTENDO_UNLOCK_MODE_RESTORE = "restore_previous"
VALID_NINTENDO_UNLOCK_MODES = (
    NINTENDO_UNLOCK_MODE_SYNC_LIMIT,
    NINTENDO_UNLOCK_MODE_UNLIMITED,
    NINTENDO_UNLOCK_MODE_RESTORE,
)

SIGNAL_DEVICE_UPDATED = "passable_screen_time_device_updated"
SIGNAL_DEVICE_ADDED = "passable_screen_time_device_added"
SIGNAL_ENGINE_UPDATED = "passable_screen_time_engine_updated"
SIGNAL_STORAGE_UPDATED = "passable_screen_time_storage_updated"

EVENT_LOCKOUT_ATTEMPT = "passable_screen_time_lockout_attempt"
EVENT_LOCKOUT_CLEARED = "passable_screen_time_lockout_cleared"
DEFAULT_NOTIFICATION_COOLDOWN = 120
PRESENCE_FILTER_ALL = "all"
PRESENCE_FILTER_HOME_ONLY = "home_only"
VALID_PRESENCE_FILTERS = (PRESENCE_FILTER_ALL, PRESENCE_FILTER_HOME_ONLY)

FRONTEND_URL_PATH = "/passable_screen_time_frontend/passable-screen-time-card.js"

# Known streaming application packages & source names
APP_MAPPINGS: dict[str, str] = {
    "com.netflix.ninja": "Netflix",
    "netflix": "Netflix",
    "com.disney.disneyplus": "Disney+",
    "disney": "Disney+",
    "disney+": "Disney+",
    "com.google.android.youtube.tv": "YouTube",
    "youtube": "YouTube",
    "com.google.android.apps.youtube.kids": "YouTube Kids",
    "youtube kids": "YouTube Kids",
    "com.amazon.amazonvideo.livingroom": "Prime Video",
    "prime video": "Prime Video",
    "amazon video": "Prime Video",
    "com.plexapp.android": "Plex",
    "plex": "Plex",
    "com.apple.atve.androidtv.appletv": "Apple TV",
    "apple tv": "Apple TV",
    "com.pbs.video": "PBS KIDS",
    "pbs kids": "PBS KIDS",
    "pbs": "PBS KIDS",
    "com.hulu.livingroomplus": "Hulu",
    "hulu": "Hulu",
    "com.max.android": "Max",
    "max": "Max",
    "hbo": "Max",
    "com.spotify.tv.android": "Spotify",
    "spotify": "Spotify",
    "com.paramountplus.firetv": "Paramount+",
    "paramount+": "Paramount+",
    "com.peacocktv.peacockandroid": "Peacock",
    "peacock": "Peacock",
}

# Android TV / TV system background launcher packages to exclude from streaming telemetry
IGNORED_APPS: set[str] = {
    "com.google.android.apps.tv.launcherx",
    "com.tcl.tv",
    "system",
    "android",
    "home",
    "launcher",
    "com.google.android.tvlauncher",
    "com.android.tv.settings",
}
