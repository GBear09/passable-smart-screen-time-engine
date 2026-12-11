"""Adapter registry and automatic device-type detection."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from ..const import (
    DEVICE_TYPE_MEDIA_PLAYER,
    DEVICE_TYPE_NETWORK_SWITCH,
    DEVICE_TYPE_NINTENDO_SWITCH,
    DEVICE_TYPE_PAUSE_SWITCH,
    DEVICE_TYPE_POWER_SWITCH,
)
from .base import AdapterLockContext, DeviceAdapter, DeviceCapabilities
from .media_player import MediaPlayerAdapter
from .nintendo_switch import (
    NintendoSwitchAdapter,
    discover_nintendo_entities,
    resolve_nintendo_device_name,
)
from .switches import PauseSwitchAdapter, PowerSwitchAdapter
from .telemetry import (
    calculate_screen_time_from_states,
    extract_media_app_name,
    is_entity_state_active,
    parse_numeric_duration_minutes,
)

_MEDIA_PLAYER_ADAPTER = MediaPlayerAdapter()
_PAUSE_SWITCH_ADAPTER = PauseSwitchAdapter()
_POWER_SWITCH_ADAPTER = PowerSwitchAdapter()
_NINTENDO_SWITCH_ADAPTER = NintendoSwitchAdapter()

ADAPTER_REGISTRY: dict[str, DeviceAdapter] = {
    DEVICE_TYPE_MEDIA_PLAYER: _MEDIA_PLAYER_ADAPTER,
    DEVICE_TYPE_PAUSE_SWITCH: _PAUSE_SWITCH_ADAPTER,
    DEVICE_TYPE_NETWORK_SWITCH: _PAUSE_SWITCH_ADAPTER,  # Legacy alias
    DEVICE_TYPE_POWER_SWITCH: _POWER_SWITCH_ADAPTER,
    DEVICE_TYPE_NINTENDO_SWITCH: _NINTENDO_SWITCH_ADAPTER,
}

CANONICAL_ADAPTERS: tuple[DeviceAdapter, ...] = (
    _MEDIA_PLAYER_ADAPTER,
    _PAUSE_SWITCH_ADAPTER,
    _POWER_SWITCH_ADAPTER,
    _NINTENDO_SWITCH_ADAPTER,
)

_PAUSE_SWITCH_KEYWORDS = ("pause", "paused", "block", "blocked", "lock", "suspend", "eero", "wifi", "wireless")


def normalize_device_type(raw_type: str | None) -> str:
    """Normalize a stored/requested device_type string to a canonical adapter key."""
    if raw_type == DEVICE_TYPE_NETWORK_SWITCH:
        return DEVICE_TYPE_PAUSE_SWITCH
    if raw_type in ADAPTER_REGISTRY:
        return raw_type
    return DEVICE_TYPE_MEDIA_PLAYER


def get_adapter(dev_or_type: dict[str, Any] | str | None) -> DeviceAdapter:
    """Resolve the DeviceAdapter for a device dictionary or device_type string."""
    if isinstance(dev_or_type, dict):
        raw = dev_or_type.get("device_type")
        if not raw:
            target = dev_or_type.get("target_entity", "")
            raw = DEVICE_TYPE_PAUSE_SWITCH if target.startswith("switch.") else DEVICE_TYPE_MEDIA_PLAYER
        return ADAPTER_REGISTRY.get(raw, _MEDIA_PLAYER_ADAPTER)
    if isinstance(dev_or_type, str):
        return ADAPTER_REGISTRY.get(dev_or_type, _MEDIA_PLAYER_ADAPTER)
    return _MEDIA_PLAYER_ADAPTER


def is_nintendo_parental_entity(hass: HomeAssistant, entity_id: str) -> bool:
    """Return True if entity_id belongs to Home Assistant's nintendo_parental_controls integration."""
    if not entity_id:
        return False
    try:
        from homeassistant.helpers import entity_registry as er

        ent_reg = er.async_get(hass)
        entry = ent_reg.async_get(entity_id)
        if entry and entry.platform == "nintendo_parental_controls":
            return True
    except Exception:
        pass
    low = entity_id.lower()
    return "nintendo_switch" in low and (
        "suspend_software" in low or "max_screentime" in low
    )


def detect_device_type(hass: HomeAssistant, entity_id: str) -> str:
    """Infer the best default DeviceAdapter type for an HA entity."""
    if not entity_id:
        return DEVICE_TYPE_MEDIA_PLAYER
    if is_nintendo_parental_entity(hass, entity_id):
        return DEVICE_TYPE_NINTENDO_SWITCH
    if entity_id.startswith("media_player."):
        return DEVICE_TYPE_MEDIA_PLAYER
    if entity_id.startswith("switch."):
        low = entity_id.lower()
        st = hass.states.get(entity_id)
        fname = (st.attributes.get("friendly_name") or "").lower() if st else ""
        # Check entity registry platform for eero or known pause integrations
        try:
            from homeassistant.helpers import entity_registry as er

            ent_reg = er.async_get(hass)
            entry = ent_reg.async_get(entity_id)
            if entry and entry.platform in ("eero",):
                return DEVICE_TYPE_PAUSE_SWITCH
        except Exception:
            pass
        if any(k in low or k in fname for k in _PAUSE_SWITCH_KEYWORDS):
            return DEVICE_TYPE_PAUSE_SWITCH
        return DEVICE_TYPE_POWER_SWITCH
    return DEVICE_TYPE_MEDIA_PLAYER


def get_adapter_type_catalog() -> list[dict[str, Any]]:
    """Return metadata for all canonical adapter types for frontend pickers."""
    return [
        {
            "id": a.device_type,
            "label": a.label,
            "description": a.description,
            "default_category": a.default_category,
            "default_icon": a.default_icon,
            "default_track_screen_time": a.default_track_screen_time,
            "default_daily_limit_enabled": a.default_daily_limit_enabled,
        }
        for a in CANONICAL_ADAPTERS
    ]


__all__ = [
    "ADAPTER_REGISTRY",
    "AdapterLockContext",
    "CANONICAL_ADAPTERS",
    "DeviceAdapter",
    "DeviceCapabilities",
    "MediaPlayerAdapter",
    "NintendoSwitchAdapter",
    "PauseSwitchAdapter",
    "PowerSwitchAdapter",
    "calculate_screen_time_from_states",
    "detect_device_type",
    "discover_nintendo_entities",
    "extract_media_app_name",
    "get_adapter",
    "get_adapter_type_catalog",
    "is_entity_state_active",
    "is_nintendo_parental_entity",
    "normalize_device_type",
    "parse_numeric_duration_minutes",
    "resolve_nintendo_device_name",
]
