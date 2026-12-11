"""Media player adapter for Smart TVs, streaming boxes, and media_player entities."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from ..const import DEVICE_TYPE_MEDIA_PLAYER
from .base import AdapterLockContext, DeviceAdapter, DeviceCapabilities
from .telemetry import extract_media_app_name, is_entity_state_active


class MediaPlayerAdapter(DeviceAdapter):
    """Adapter for Smart TVs & media_player entities."""

    device_type = DEVICE_TYPE_MEDIA_PLAYER
    label = "Media Player / Smart TV"
    description = "Turns off a media_player when locked; optionally turns it on when unlocked."
    default_category = "tv"
    default_icon = "mdi:television"
    default_track_screen_time = True
    default_daily_limit_enabled = True
    default_auto_unlock_hardware = False
    invert_target_for_recorder = False

    def is_bypassed_while_locked(
        self, hass: HomeAssistant, dev: dict[str, Any]
    ) -> bool:
        target = dev.get("target_entity")
        if not target:
            return False
        st = hass.states.get(target)
        if not st:
            return False
        return is_entity_state_active(st.state, "media_player")

    def is_device_in_use(
        self, hass: HomeAssistant, dev: dict[str, Any]
    ) -> bool:
        return self.is_bypassed_while_locked(hass, dev)

    def get_status_label(
        self, hass: HomeAssistant, dev: dict[str, Any]
    ) -> str:
        if self.is_device_in_use(hass, dev):
            app = self.get_active_app(hass, dev)
            if app and app != "None":
                return f"▶ {app}"
            return "Screen On"
        return "Off"

    def get_capabilities(self, dev: dict[str, Any]) -> dict[str, Any]:
        return DeviceCapabilities(
            device_type=self.device_type,
            label=self.label,
            description=self.description,
            supports_power_toggle=True,
            power_toggle_label="Toggle Power",
            active_label="On",
            inactive_label="Off",
            locked_hardware_label="Turned Off",
            has_native_screen_time=bool(dev.get("screen_time_entity")),
            supports_apps=True,
            supports_auto_restore=False,
        ).to_dict()

    async def async_lock(
        self,
        hass: HomeAssistant,
        dev: dict[str, Any],
        context: AdapterLockContext | None = None,
    ) -> dict[str, Any] | None:
        target = dev.get("target_entity")
        if not target or not hass.states.get(target):
            return None
        await hass.services.async_call(
            "media_player",
            "turn_off",
            {"entity_id": target},
            blocking=True,
        )
        return None

    async def async_unlock(
        self,
        hass: HomeAssistant,
        dev: dict[str, Any],
        power_on: bool = False,
        context: AdapterLockContext | None = None,
    ) -> dict[str, Any] | None:
        if not power_on:
            return None
        target = dev.get("target_entity")
        if not target or not hass.states.get(target):
            return None
        await hass.services.async_call(
            "media_player",
            "turn_on",
            {"entity_id": target},
            blocking=False,
        )
        return None

    async def async_toggle_power(
        self, hass: HomeAssistant, dev: dict[str, Any]
    ) -> bool:
        target = dev.get("target_entity")
        if not target:
            return False
        await hass.services.async_call(
            "media_player",
            "toggle",
            {"entity_id": target},
            blocking=False,
        )
        return True

    def get_active_app(
        self, hass: HomeAssistant, dev: dict[str, Any]
    ) -> str | None:
        target = dev.get("target_entity")
        if not target:
            return None
        st = hass.states.get(target)
        if not st or not is_entity_state_active(st.state, "media_player"):
            return "None"
        return extract_media_app_name(st) or "None"
