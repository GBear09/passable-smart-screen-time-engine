"""Switch-based adapters for inverted Wi-Fi pause switches and standard power/allow switches."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from ..const import DEVICE_TYPE_PAUSE_SWITCH, DEVICE_TYPE_POWER_SWITCH
from .base import AdapterLockContext, DeviceAdapter, DeviceCapabilities
from .telemetry import is_entity_state_active


class PauseSwitchAdapter(DeviceAdapter):
    """Adapter for inverted pause/block switches (ON = paused/locked, OFF = allowed).

    Examples: eero Wi-Fi Pause switches, router client pause/block toggles.
    """

    device_type = DEVICE_TYPE_PAUSE_SWITCH
    label = "Wi-Fi / Pause Switch (ON = Locked)"
    description = "Turns switch ON to pause/block access (e.g. eero Wi-Fi Pause) and OFF to restore access."
    default_category = "network"
    default_icon = "mdi:wifi-lock"
    default_track_screen_time = False
    default_daily_limit_enabled = False
    default_auto_unlock_hardware = True
    invert_target_for_recorder = True

    def is_bypassed_while_locked(
        self, hass: HomeAssistant, dev: dict[str, Any]
    ) -> bool:
        target = dev.get("target_entity")
        if not target:
            return False
        st = hass.states.get(target)
        if not st:
            return False
        return st.state == "off"

    def is_device_in_use(
        self, hass: HomeAssistant, dev: dict[str, Any]
    ) -> bool:
        st_ent = dev.get("screen_time_entity")
        if st_ent:
            st_obj = hass.states.get(st_ent)
            if st_obj:
                dom = st_ent.split(".", 1)[0]
                if dom in ("binary_sensor", "switch", "media_player"):
                    return is_entity_state_active(st_obj.state, dom, invert_switch=False)
        target = dev.get("target_entity")
        if not target:
            return False
        st = hass.states.get(target)
        return bool(st and st.state == "off")

    def get_status_label(
        self, hass: HomeAssistant, dev: dict[str, Any]
    ) -> str:
        target = dev.get("target_entity")
        st = hass.states.get(target) if target else None
        if st and st.state == "on":
            return "Wi-Fi Paused"
        if st and st.state == "off":
            return "Wi-Fi Allowed"
        return "Unavailable"

    def get_capabilities(self, dev: dict[str, Any]) -> dict[str, Any]:
        return DeviceCapabilities(
            device_type=self.device_type,
            label=self.label,
            description=self.description,
            supports_power_toggle=True,
            power_toggle_label="Toggle Wi-Fi Pause",
            active_label="Wi-Fi On",
            inactive_label="Paused",
            locked_hardware_label="Wi-Fi Paused",
            has_native_screen_time=bool(dev.get("screen_time_entity")),
            supports_apps=False,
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
            "switch",
            "turn_on",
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
        target = dev.get("target_entity")
        if not target or not hass.states.get(target):
            return None
        await hass.services.async_call(
            "switch",
            "turn_off",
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
            "switch",
            "toggle",
            {"entity_id": target},
            blocking=False,
        )
        return True


class PowerSwitchAdapter(DeviceAdapter):
    """Adapter for standard switches/smart plugs (OFF = locked/disabled, ON = allowed/powered).

    Examples: Zigbee/Wi-Fi smart plugs, relay switches, or router "Internet Allow" switches.
    """

    device_type = DEVICE_TYPE_POWER_SWITCH
    label = "Power / Allow Switch (OFF = Locked)"
    description = "Turns switch OFF to lock/cut power (e.g. smart plug or Internet Allow switch) and ON to enable."
    default_category = "other"
    default_icon = "mdi:power-plug"
    default_track_screen_time = True
    default_daily_limit_enabled = True
    default_auto_unlock_hardware = True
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
        return st.state == "on"

    def is_device_in_use(
        self, hass: HomeAssistant, dev: dict[str, Any]
    ) -> bool:
        st_ent = dev.get("screen_time_entity")
        if st_ent:
            st_obj = hass.states.get(st_ent)
            if st_obj:
                dom = st_ent.split(".", 1)[0]
                if dom in ("binary_sensor", "switch", "media_player"):
                    return is_entity_state_active(st_obj.state, dom, invert_switch=False)
        target = dev.get("target_entity")
        if not target:
            return False
        st = hass.states.get(target)
        return bool(st and st.state == "on")

    def get_status_label(
        self, hass: HomeAssistant, dev: dict[str, Any]
    ) -> str:
        target = dev.get("target_entity")
        st = hass.states.get(target) if target else None
        if st and st.state == "on":
            return "Powered On"
        if st and st.state == "off":
            return "Powered Off"
        return "Unavailable"

    def get_capabilities(self, dev: dict[str, Any]) -> dict[str, Any]:
        return DeviceCapabilities(
            device_type=self.device_type,
            label=self.label,
            description=self.description,
            supports_power_toggle=True,
            power_toggle_label="Toggle Power",
            active_label="On",
            inactive_label="Off",
            locked_hardware_label="Powered Off",
            has_native_screen_time=bool(dev.get("screen_time_entity")),
            supports_apps=False,
            supports_auto_restore=True,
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
            "switch",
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
        cfg = dev.get("adapter_config") or {}
        auto_restore = cfg.get("auto_restore_on_unlock", True)
        if not power_on and not auto_restore:
            return None
        target = dev.get("target_entity")
        if not target or not hass.states.get(target):
            return None
        await hass.services.async_call(
            "switch",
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
            "switch",
            "toggle",
            {"entity_id": target},
            blocking=False,
        )
        return True
