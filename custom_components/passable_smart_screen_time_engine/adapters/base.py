"""Base interface and capability definitions for screen time device adapters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass
from typing import Any

from homeassistant.core import HomeAssistant

from .telemetry import parse_numeric_duration_minutes


@dataclass(frozen=True)
class AdapterLockContext:
    """Contextual policy state passed from the engine to a device adapter."""

    effective_daily_limit: int | None = None
    bonus_minutes_today: int = 0
    daily_limit_overridden_today: bool = False
    timer_mode: str | None = None
    timer_remaining_minutes: float | None = None
    reason: str | None = None


@dataclass(frozen=True)
class DeviceCapabilities:
    """Capability & UI metadata advertised to the frontend card."""

    device_type: str
    label: str
    description: str
    supports_power_toggle: bool
    power_toggle_label: str
    active_label: str
    inactive_label: str
    locked_hardware_label: str
    has_native_screen_time: bool = False
    supports_apps: bool = False
    supports_auto_restore: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Serialize capabilities for JSON / WebSocket snapshots."""
        return asdict(self)


class DeviceAdapter(ABC):
    """Abstract base class for a modular screen-time device control scheme."""

    device_type: str = ""
    label: str = ""
    description: str = ""
    default_category: str = "other"
    default_icon: str = "mdi:devices"
    default_track_screen_time: bool = True
    default_daily_limit_enabled: bool = True
    default_auto_unlock_hardware: bool = False
    invert_target_for_recorder: bool = False

    # Enforcement retry timing (local hardware defaults; cloud adapters override)
    enforce_max_attempts: int = 10
    enforce_retry_delay: float = 8.0
    enforce_verify_delay: float = 2.0
    enforce_debounce_seconds: float = 6.0
    enforce_post_lock_grace_seconds: float = 15.0

    def get_watched_entities(self, dev: dict[str, Any]) -> list[str]:
        """Return all HA entity IDs that should be monitored for this device."""
        watched: list[str] = []
        target = dev.get("target_entity")
        if target:
            watched.append(target)
        st_ent = dev.get("screen_time_entity")
        if st_ent and st_ent not in watched:
            watched.append(st_ent)
        return watched

    def get_primary_entity(self, dev: dict[str, Any]) -> str | None:
        """Return the primary entity ID used for target_state display."""
        return dev.get("target_entity")

    @abstractmethod
    def is_bypassed_while_locked(
        self, hass: HomeAssistant, dev: dict[str, Any]
    ) -> bool:
        """Return True if hardware state currently violates an active lockout."""

    @abstractmethod
    def is_device_in_use(
        self, hass: HomeAssistant, dev: dict[str, Any]
    ) -> bool:
        """Return True if the device is currently active/in-use for UI & tracking."""

    @abstractmethod
    def get_status_label(
        self, hass: HomeAssistant, dev: dict[str, Any]
    ) -> str:
        """Return concise human-readable hardware status label."""

    @abstractmethod
    def get_capabilities(self, dev: dict[str, Any]) -> dict[str, Any]:
        """Return UI capability dictionary for this device."""

    @abstractmethod
    async def async_lock(
        self,
        hass: HomeAssistant,
        dev: dict[str, Any],
        context: AdapterLockContext | None = None,
    ) -> dict[str, Any] | None:
        """Enforce lockout on hardware. Optionally returns adapter_config updates."""

    @abstractmethod
    async def async_unlock(
        self,
        hass: HomeAssistant,
        dev: dict[str, Any],
        power_on: bool = False,
        context: AdapterLockContext | None = None,
    ) -> dict[str, Any] | None:
        """Lift lockout on hardware. Optionally returns adapter_config updates."""

    async def async_sync_limits(
        self,
        hass: HomeAssistant,
        dev: dict[str, Any],
        context: AdapterLockContext,
    ) -> None:
        """Synchronize updated daily limit, bonus time, or timer to hardware if supported."""

    async def async_toggle_power(
        self, hass: HomeAssistant, dev: dict[str, Any]
    ) -> bool:
        """Toggle device power/pause if supported; returns True if executed."""
        return False

    def get_native_screen_time_minutes(
        self, hass: HomeAssistant, dev: dict[str, Any]
    ) -> int | None:
        """Return direct numeric daily usage minutes if backed by a duration sensor."""
        st_ent = dev.get("screen_time_entity")
        if st_ent:
            st_obj = hass.states.get(st_ent)
            return parse_numeric_duration_minutes(st_obj)
        return None

    def get_active_app(
        self, hass: HomeAssistant, dev: dict[str, Any]
    ) -> str | None:
        """Return active application name if supported, else None."""
        return None
