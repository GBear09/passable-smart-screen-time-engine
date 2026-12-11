"""Shared screen time telemetry & duration sensor utilities."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import homeassistant.util.dt as dt_util

from ..const import APP_MAPPINGS, IGNORED_APPS

_MINUTE_UNITS = {"min", "mins", "minute", "minutes", "m"}
_HOUR_UNITS = {"h", "hr", "hrs", "hour", "hours"}
_SECOND_UNITS = {"s", "sec", "secs", "second", "seconds"}
_ACTIVE_STATES = {"on", "active", "playing", "home"}
_INACTIVE_MEDIA_STATES = {"off", "standby", "unavailable", "unknown"}


def parse_numeric_duration_minutes(state_obj: Any) -> int | None:
    """Parse a Home Assistant duration sensor state into whole minutes, or None."""
    if not state_obj:
        return None
    eid = getattr(state_obj, "entity_id", "") or ""
    domain = eid.split(".", 1)[0] if "." in eid else ""
    if domain not in ("sensor", "number"):
        return None

    raw_state = getattr(state_obj, "state", None)
    if raw_state in (None, "", "unknown", "unavailable", "none", "None"):
        return None

    attrs = getattr(state_obj, "attributes", None) or {}
    dev_class = str(attrs.get("device_class") or "").lower()
    unit = str(attrs.get("unit_of_measurement") or "").strip().lower()

    if dev_class != "duration" and unit not in (_MINUTE_UNITS | _HOUR_UNITS | _SECOND_UNITS):
        return None

    try:
        val = float(raw_state)
    except (TypeError, ValueError):
        return None

    if val < 0:
        return None

    if unit in _HOUR_UNITS:
        return max(0, int(round(val * 60.0)))
    if unit in _SECOND_UNITS:
        return max(0, int(round(val / 60.0)))
    return max(0, int(round(val)))


def extract_media_app_name(state_obj: Any) -> str | None:
    """Extract normalized streaming app name from a media_player state object."""
    if not state_obj or not hasattr(state_obj, "attributes"):
        return None
    attrs = state_obj.attributes or {}
    raw_app = attrs.get("app_id") or attrs.get("app_name") or attrs.get("source")
    if not raw_app:
        return None
    raw_clean = str(raw_app).strip().lower()
    mapped = APP_MAPPINGS.get(raw_clean)
    if not mapped and raw_clean not in IGNORED_APPS:
        mapped = str(raw_app).title()
    if mapped and mapped.lower() not in IGNORED_APPS and mapped not in IGNORED_APPS:
        return mapped
    return None


def is_entity_state_active(
    state_str: str | None,
    entity_domain: str = "media_player",
    *,
    invert_switch: bool = False,
) -> bool:
    """Determine if a raw state string represents active usage for a given entity domain."""
    if not state_str or state_str in ("unavailable", "unknown"):
        return False
    low = str(state_str).lower()
    if entity_domain == "switch":
        return low == "off" if invert_switch else low == "on"
    if entity_domain == "binary_sensor":
        return low in _ACTIVE_STATES
    if entity_domain == "media_player":
        return low not in _INACTIVE_MEDIA_STATES
    return low in _ACTIVE_STATES


def calculate_screen_time_from_states(
    states: list[Any],
    start_time: datetime,
    end_time: datetime,
    *,
    entity_domain: str = "media_player",
    invert_switch: bool = False,
) -> tuple[int, list[str], str]:
    """Calculate total active minutes, apps used, and current active app from state history."""
    start_utc = dt_util.as_utc(start_time)
    end_utc = dt_util.as_utc(end_time)

    if not states:
        return 0, [], "None"

    sorted_states = sorted(
        states,
        key=lambda s: dt_util.as_utc(s.last_changed)
        if getattr(s, "last_changed", None)
        else start_utc,
    )

    total_seconds = 0.0
    apps_used: list[str] = []
    active_app = "None"

    for i, state in enumerate(sorted_states):
        is_active = is_entity_state_active(
            getattr(state, "state", None),
            entity_domain=entity_domain,
            invert_switch=invert_switch,
        )

        if entity_domain == "media_player" and is_active:
            mapped_name = extract_media_app_name(state)
            if mapped_name:
                if mapped_name not in apps_used:
                    apps_used.append(mapped_name)
                if i == len(sorted_states) - 1:
                    active_app = mapped_name
        elif i == len(sorted_states) - 1:
            active_app = "None"

        if not is_active:
            continue

        state_start = (
            dt_util.as_utc(state.last_changed)
            if getattr(state, "last_changed", None)
            else start_utc
        )
        if state_start < start_utc:
            state_start = start_utc

        if i + 1 < len(sorted_states):
            next_state = sorted_states[i + 1]
            state_end = (
                dt_util.as_utc(next_state.last_changed)
                if getattr(next_state, "last_changed", None)
                else end_utc
            )
        else:
            state_end = end_utc

        if state_end > end_utc:
            state_end = end_utc

        duration = (state_end - state_start).total_seconds()
        if duration > 0:
            total_seconds += duration

    total_minutes = int(round(total_seconds / 60.0))
    return total_minutes, apps_used, active_app
