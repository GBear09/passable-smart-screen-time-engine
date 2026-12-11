"""Nintendo Switch Parental Controls adapter."""

from __future__ import annotations

from datetime import timedelta
import logging
import math
from typing import Any

from homeassistant.core import HomeAssistant
import homeassistant.util.dt as dt_util

from ..const import (
    DEVICE_TYPE_NINTENDO_SWITCH,
    NINTENDO_UNLOCK_MODE_RESTORE,
    NINTENDO_UNLOCK_MODE_SYNC_LIMIT,
    NINTENDO_UNLOCK_MODE_UNLIMITED,
    TIMER_MODE_UNLOCK,
    TIMER_MODE_WIND_DOWN,
)
from .base import AdapterLockContext, DeviceAdapter, DeviceCapabilities
from .telemetry import is_entity_state_active, parse_numeric_duration_minutes

_LOGGER = logging.getLogger(__name__)

NINTENDO_MIN_LIMIT = 1
NINTENDO_MAX_LIMIT = 360
NINTENDO_UNLIMITED = -1
NINTENDO_ACTIVE_WINDOW = timedelta(minutes=10)


def _safe_float(state_obj: Any) -> float | None:
    """Safely parse a numeric entity state to float."""
    if not state_obj:
        return None
    raw = getattr(state_obj, "state", None)
    if raw in (None, "", "unknown", "unavailable", "none", "None"):
        return None
    try:
        return float(raw)
    except (TypeError, ValueError):
        return None


def discover_nintendo_entities(
    hass: HomeAssistant, entity_id: str
) -> dict[str, str | None]:
    """Discover sibling Nintendo Switch Parental Controls entities from HA registries."""
    discovered: dict[str, str | None] = {
        "suspend_switch_entity": None,
        "max_screentime_entity": None,
        "used_screentime_entity": None,
        "remaining_screentime_entity": None,
    }
    if not entity_id:
        return discovered

    # 1. Primary path: Home Assistant Entity Registry sibling lookup by device_id
    try:
        from homeassistant.helpers import entity_registry as er

        ent_reg = er.async_get(hass)
        entry = ent_reg.async_get(entity_id)
        if entry and entry.device_id:
            for sib in er.async_entries_for_device(ent_reg, entry.device_id, include_disabled_entities=False):
                tkey = getattr(sib, "translation_key", None) or ""
                uid = getattr(sib, "unique_id", None) or ""
                sid = sib.entity_id

                if tkey == "suspend_software" or uid.endswith("_suspend_software"):
                    discovered["suspend_switch_entity"] = sid
                elif tkey == "today_max_screentime" or uid.endswith("_today_max_screentime"):
                    discovered["max_screentime_entity"] = sid
                elif tkey == "playing_time" or uid.endswith("_playing_time"):
                    discovered["used_screentime_entity"] = sid
                elif tkey == "time_remaining" or uid.endswith("_time_remaining"):
                    discovered["remaining_screentime_entity"] = sid
    except Exception as err:
        _LOGGER.debug("Nintendo registry discovery fallback for %s: %s", entity_id, err)

    # 2. Fallback: stem/prefix matching across hass.states (works in lightweight tests or custom helpers)
    if entity_id.startswith("switch.") and not discovered["suspend_switch_entity"]:
        if "suspend_software" in entity_id:
            discovered["suspend_switch_entity"] = entity_id
    elif entity_id.startswith("number.") and not discovered["max_screentime_entity"]:
        if "max_screentime" in entity_id:
            discovered["max_screentime_entity"] = entity_id

    slug = entity_id.split(".", 1)[-1]
    stem = slug
    for suffix in (
        "_suspend_software",
        "_max_screentime_today",
        "_used_screen_time",
        "_screen_time_remaining",
    ):
        if stem.endswith(suffix):
            stem = stem[: -len(suffix)]
            break

    if stem:
        if not discovered["suspend_switch_entity"]:
            cand = f"switch.{stem}_suspend_software"
            if hass.states.get(cand):
                discovered["suspend_switch_entity"] = cand
        if not discovered["max_screentime_entity"]:
            cand = f"number.{stem}_max_screentime_today"
            if hass.states.get(cand):
                discovered["max_screentime_entity"] = cand
        if not discovered["used_screentime_entity"]:
            cand = f"sensor.{stem}_used_screen_time"
            if hass.states.get(cand):
                discovered["used_screentime_entity"] = cand
        if not discovered["remaining_screentime_entity"]:
            cand = f"sensor.{stem}_screen_time_remaining"
            if hass.states.get(cand):
                discovered["remaining_screentime_entity"] = cand

    return discovered


def resolve_nintendo_device_name(
    hass: HomeAssistant, entity_id: str
) -> str | None:
    """Resolve clean Nintendo Switch device name from HA Device Registry."""
    try:
        from homeassistant.helpers import device_registry as dr, entity_registry as er

        ent_reg = er.async_get(hass)
        entry = ent_reg.async_get(entity_id)
        if entry and entry.device_id:
            dev_reg = dr.async_get(hass)
            dev_entry = dev_reg.async_get(entry.device_id)
            if dev_entry:
                return dev_entry.name_by_user or dev_entry.name
    except Exception:
        pass
    return None


class NintendoSwitchAdapter(DeviceAdapter):
    """Adapter for Home Assistant's nintendo_parental_controls integration.

    Locking turns `suspend_software` ON and sets `max_screentime_today` to `0` so
    software suspends immediately. Unlocking keeps `suspend_software` ON and sets
    `max_screentime_today` according to the active timer, effective daily limit,
    or `-1` (unlimited).
    """

    device_type = DEVICE_TYPE_NINTENDO_SWITCH
    label = "Nintendo Switch Parental Controls"
    description = (
        "Enables Suspend Software and sets Max Screentime Today to 0 min to lock "
        "immediately; syncs daily limits, bonus time, and unlock timers when unlocked."
    )
    default_category = "gaming"
    default_icon = "mdi:nintendo-switch"
    default_track_screen_time = True
    default_daily_limit_enabled = True
    default_auto_unlock_hardware = True
    invert_target_for_recorder = False

    # Cloud-friendly retry policy (respect Nintendo Parental Controls API rate limits)
    enforce_max_attempts = 3
    enforce_retry_delay = 15.0
    enforce_verify_delay = 3.0
    enforce_debounce_seconds = 12.0
    enforce_post_lock_grace_seconds = 25.0

    def _resolve_entities(
        self, hass: HomeAssistant | None, dev: dict[str, Any]
    ) -> dict[str, str | None]:
        """Return merged Nintendo entity links from adapter_config + live fallback."""
        cfg = dev.get("adapter_config") or {}
        result = {
            "suspend_switch_entity": cfg.get("suspend_switch_entity"),
            "max_screentime_entity": cfg.get("max_screentime_entity"),
            "used_screentime_entity": cfg.get("used_screentime_entity"),
            "remaining_screentime_entity": cfg.get("remaining_screentime_entity"),
        }
        target = dev.get("target_entity")
        if hass and target and not all(result.values()):
            discovered = discover_nintendo_entities(hass, target)
            for k, v in discovered.items():
                if not result.get(k) and v:
                    result[k] = v
        # Ensure target itself fills its natural slot if unset
        if target:
            if target.startswith("switch.") and not result["suspend_switch_entity"]:
                result["suspend_switch_entity"] = target
            elif target.startswith("number.") and not result["max_screentime_entity"]:
                result["max_screentime_entity"] = target
        return result

    def get_primary_entity(self, dev: dict[str, Any]) -> str | None:
        cfg = dev.get("adapter_config") or {}
        return cfg.get("max_screentime_entity") or dev.get("target_entity")

    def get_watched_entities(self, dev: dict[str, Any]) -> list[str]:
        watched: list[str] = []
        cfg = dev.get("adapter_config") or {}
        candidates = [
            dev.get("target_entity"),
            cfg.get("suspend_switch_entity"),
            cfg.get("max_screentime_entity"),
            cfg.get("used_screentime_entity"),
            cfg.get("remaining_screentime_entity"),
            dev.get("screen_time_entity"),
        ]
        for ent in candidates:
            if ent and ent not in watched:
                watched.append(ent)
        return watched

    def is_bypassed_while_locked(
        self, hass: HomeAssistant, dev: dict[str, Any]
    ) -> bool:
        """Locked Nintendo Switch is bypassed if suspend_software != on OR max_screentime != 0."""
        ents = self._resolve_entities(hass, dev)
        suspend_ent = ents.get("suspend_switch_entity")
        max_ent = ents.get("max_screentime_entity")

        if suspend_ent:
            sw_st = hass.states.get(suspend_ent)
            if sw_st and sw_st.state not in ("unavailable", "unknown") and sw_st.state != "on":
                return True

        if max_ent:
            num_val = _safe_float(hass.states.get(max_ent))
            if num_val is not None and num_val != 0.0:
                return True

        return False

    def is_device_in_use(
        self, hass: HomeAssistant, dev: dict[str, Any]
    ) -> bool:
        """Return True if a companion active sensor is on or Nintendo usage recently increased."""
        ents = self._resolve_entities(hass, dev)
        used_ent = ents.get("used_screentime_entity")

        # Optional non-duration companion sensor (e.g. smart plug power sensor or binary sensor)
        custom_st = dev.get("screen_time_entity")
        if custom_st and custom_st != used_ent:
            st_obj = hass.states.get(custom_st)
            if st_obj:
                dom = custom_st.split(".", 1)[0]
                if dom in ("binary_sensor", "switch", "media_player"):
                    return is_entity_state_active(st_obj.state, dom, invert_switch=False)

        if dev.get("locked", False):
            return False

        max_ent = ents.get("max_screentime_entity")
        suspend_ent = ents.get("suspend_switch_entity")
        max_val = _safe_float(hass.states.get(max_ent)) if max_ent else None
        sw_st = hass.states.get(suspend_ent) if suspend_ent else None
        if sw_st and sw_st.state == "on" and max_val == 0.0:
            return False

        # Detect recent active gameplay if used_screen_time increased within the last 10 minutes
        if used_ent:
            used_st = hass.states.get(used_ent)
            used_mins = parse_numeric_duration_minutes(used_st)
            if used_st and used_mins and used_mins > 0:
                last_changed = getattr(used_st, "last_changed", None)
                if last_changed:
                    try:
                        age = dt_util.utcnow() - dt_util.as_utc(last_changed)
                        if timedelta(0) <= age <= NINTENDO_ACTIVE_WINDOW:
                            return True
                    except Exception:
                        pass
        return False

    def get_status_label(
        self, hass: HomeAssistant, dev: dict[str, Any]
    ) -> str:
        ents = self._resolve_entities(hass, dev)
        suspend_ent = ents.get("suspend_switch_entity")
        max_ent = ents.get("max_screentime_entity")
        rem_ent = ents.get("remaining_screentime_entity")

        sw_st = hass.states.get(suspend_ent) if suspend_ent else None
        max_val = _safe_float(hass.states.get(max_ent)) if max_ent else None
        rem_mins = parse_numeric_duration_minutes(hass.states.get(rem_ent)) if rem_ent else None

        if max_val == 0.0 and (not sw_st or sw_st.state == "on"):
            return "Suspended"

        prefix = "Playing" if self.is_device_in_use(hass, dev) else "Playable"
        if max_val == float(NINTENDO_UNLIMITED):
            return f"{prefix} · Unlimited"
        if rem_mins is not None:
            return f"{prefix} · {rem_mins}m left"
        if max_val is not None and max_val > 0:
            return f"{prefix} · {int(round(max_val))}m cap"
        return prefix

    def get_capabilities(self, dev: dict[str, Any]) -> dict[str, Any]:
        return DeviceCapabilities(
            device_type=self.device_type,
            label=self.label,
            description=self.description,
            supports_power_toggle=False,
            power_toggle_label="",
            active_label="Playing",
            inactive_label="Playable",
            locked_hardware_label="Suspended",
            has_native_screen_time=True,
            supports_apps=False,
            supports_auto_restore=False,
        ).to_dict()

    def get_native_screen_time_minutes(
        self, hass: HomeAssistant, dev: dict[str, Any]
    ) -> int | None:
        ents = self._resolve_entities(hass, dev)
        for ent in (dev.get("screen_time_entity"), ents.get("used_screentime_entity")):
            if not ent:
                continue
            mins = parse_numeric_duration_minutes(hass.states.get(ent))
            if mins is not None:
                return mins
        return None

    def _compute_unlock_target_minutes(
        self,
        hass: HomeAssistant,
        dev: dict[str, Any],
        context: AdapterLockContext | None,
    ) -> int:
        """Compute the max_screentime_today value to write when unlocking."""
        cfg = dev.get("adapter_config") or {}
        unlock_mode = cfg.get("nintendo_unlock_mode") or NINTENDO_UNLOCK_MODE_SYNC_LIMIT
        used_mins = self.get_native_screen_time_minutes(hass, dev)
        if used_mins is None:
            used_mins = int(dev.get("screen_time_today_minutes") or 0)

        # 1. Temporary unlock / wind-down timer: set exact ceiling = used + remaining timer mins
        if (
            context
            and context.timer_mode in (TIMER_MODE_UNLOCK, TIMER_MODE_WIND_DOWN)
            and context.timer_remaining_minutes is not None
            and context.timer_remaining_minutes > 0
        ):
            timer_add = max(1, int(math.ceil(context.timer_remaining_minutes)))
            return min(NINTENDO_MAX_LIMIT, max(NINTENDO_MIN_LIMIT, used_mins + timer_add))

        # 2. Explicit unlimited mode
        if unlock_mode == NINTENDO_UNLOCK_MODE_UNLIMITED:
            return NINTENDO_UNLIMITED

        # 3. Restore previously snapshotted value
        if unlock_mode == NINTENDO_UNLOCK_MODE_RESTORE:
            saved = cfg.get("nintendo_saved_limit")
            if isinstance(saved, (int, float)) and saved > 0:
                saved_int = min(NINTENDO_MAX_LIMIT, int(round(saved)))
                if saved_int > used_mins:
                    return saved_int
            return NINTENDO_UNLIMITED

        # 4. Default ("sync_limit"): sync with Passable's effective daily limit, or -1 if disabled/overridden
        if (
            context
            and context.effective_daily_limit is not None
            and not context.daily_limit_overridden_today
        ):
            eff = min(NINTENDO_MAX_LIMIT, max(NINTENDO_MIN_LIMIT, int(context.effective_daily_limit)))
            if eff > used_mins:
                return eff
        return NINTENDO_UNLIMITED

    async def async_lock(
        self,
        hass: HomeAssistant,
        dev: dict[str, Any],
        context: AdapterLockContext | None = None,
    ) -> dict[str, Any] | None:
        ents = self._resolve_entities(hass, dev)
        suspend_ent = ents.get("suspend_switch_entity")
        max_ent = ents.get("max_screentime_entity")

        config_updates: dict[str, Any] = {}

        # Snapshot positive max_screentime_today before zeroing it
        if max_ent:
            cur_val = _safe_float(hass.states.get(max_ent))
            if cur_val is not None and cur_val > 0:
                config_updates["nintendo_saved_limit"] = int(round(cur_val))

        # Step 1: Ensure Suspend Software is ON so hitting 0 min suspends immediately
        if suspend_ent and hass.states.get(suspend_ent):
            sw_st = hass.states.get(suspend_ent)
            if sw_st and sw_st.state != "on":
                await hass.services.async_call(
                    "switch",
                    "turn_on",
                    {"entity_id": suspend_ent},
                    blocking=True,
                )

        # Step 2: Set Max Screentime Today to 0 minutes
        if max_ent and hass.states.get(max_ent):
            cur_val = _safe_float(hass.states.get(max_ent))
            if cur_val != 0.0:
                await hass.services.async_call(
                    "number",
                    "set_value",
                    {"entity_id": max_ent, "value": 0},
                    blocking=True,
                )

        return config_updates or None

    async def async_unlock(
        self,
        hass: HomeAssistant,
        dev: dict[str, Any],
        power_on: bool = False,
        context: AdapterLockContext | None = None,
    ) -> dict[str, Any] | None:
        ents = self._resolve_entities(hass, dev)
        suspend_ent = ents.get("suspend_switch_entity")
        max_ent = ents.get("max_screentime_entity")

        target_mins = self._compute_unlock_target_minutes(hass, dev, context)

        # Keep suspend_software ON when enforcing a positive cap so the limit still takes effect
        if suspend_ent and hass.states.get(suspend_ent) and target_mins > 0:
            sw_st = hass.states.get(suspend_ent)
            if sw_st and sw_st.state != "on":
                await hass.services.async_call(
                    "switch",
                    "turn_on",
                    {"entity_id": suspend_ent},
                    blocking=False,
                )

        if max_ent and hass.states.get(max_ent):
            cur_val = _safe_float(hass.states.get(max_ent))
            if cur_val != float(target_mins):
                await hass.services.async_call(
                    "number",
                    "set_value",
                    {"entity_id": max_ent, "value": target_mins},
                    blocking=False,
                )
        return None

    async def async_sync_limits(
        self,
        hass: HomeAssistant,
        dev: dict[str, Any],
        context: AdapterLockContext,
    ) -> None:
        """Push updated effective daily limit, bonus time, or extended timer while unlocked."""
        if dev.get("locked", False):
            return
        await self.async_unlock(hass, dev, power_on=False, context=context)
