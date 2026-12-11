"""Unit tests for modular device adapters, Nintendo Switch controls, and migration."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import pathlib
import sys
from types import SimpleNamespace
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import tests.ha_mock  # noqa: E402, F401
from custom_components.passable_smart_screen_time_engine.adapters import (  # noqa: E402
    AdapterLockContext,
    MediaPlayerAdapter,
    NintendoSwitchAdapter,
    PauseSwitchAdapter,
    PowerSwitchAdapter,
    calculate_screen_time_from_states,
    detect_device_type,
    get_adapter,
    parse_numeric_duration_minutes,
)
from custom_components.passable_smart_screen_time_engine.const import (  # noqa: E402
    DEVICE_TYPE_MEDIA_PLAYER,
    DEVICE_TYPE_NETWORK_SWITCH,
    DEVICE_TYPE_NINTENDO_SWITCH,
    DEVICE_TYPE_PAUSE_SWITCH,
    DEVICE_TYPE_POWER_SWITCH,
    NINTENDO_UNLOCK_MODE_RESTORE,
    NINTENDO_UNLOCK_MODE_SYNC_LIMIT,
    NINTENDO_UNLOCK_MODE_UNLIMITED,
    TIMER_MODE_UNLOCK,
)
from custom_components.passable_smart_screen_time_engine.engine import (  # noqa: E402
    PassableScreenTimeEngine,
)
from custom_components.passable_smart_screen_time_engine.storage import (  # noqa: E402
    PassableScreenTimeStorage,
    get_default_device_data,
)


def make_state(entity_id: str, state: str, attributes: dict | None = None, last_changed: datetime | None = None):
    return SimpleNamespace(
        entity_id=entity_id,
        state=state,
        attributes=attributes or {},
        last_changed=last_changed or datetime.now(timezone.utc),
    )


def make_fake_hass(states_map: dict[str, SimpleNamespace] | None = None):
    states_dict = dict(states_map or {})
    hass = mock.MagicMock()
    hass.data = {}
    hass.config = SimpleNamespace(components=set())
    hass.states = mock.MagicMock()
    hass.states.get = mock.MagicMock(side_effect=lambda eid: states_dict.get(eid))
    hass.states.async_all = mock.MagicMock(side_effect=lambda: list(states_dict.values()))
    hass.bus = mock.MagicMock()
    hass.bus.async_fire = mock.MagicMock()
    hass.services = mock.MagicMock()
    hass.services.async_call = mock.AsyncMock(return_value=None)
    hass.async_create_task = mock.MagicMock(side_effect=lambda coro: coro.close() if hasattr(coro, "close") else None)
    return hass, states_dict


class TestDeviceAdapters(unittest.IsolatedAsyncioTestCase):
    """Test all 4 built-in adapters, telemetry, migration, and engine integration."""

    async def test_nintendo_switch_lock_unlock_timers_and_bypass(self) -> None:
        now = datetime.now(timezone.utc)
        states = {
            "switch.living_room_nintendo_switch_suspend_software": make_state(
                "switch.living_room_nintendo_switch_suspend_software", "off"
            ),
            "number.living_room_nintendo_switch_max_screentime_today": make_state(
                "number.living_room_nintendo_switch_max_screentime_today",
                "30",
                {"min": -1, "max": 360, "unit_of_measurement": "min"},
            ),
            "sensor.living_room_nintendo_switch_used_screen_time": make_state(
                "sensor.living_room_nintendo_switch_used_screen_time",
                "25",
                {"device_class": "duration", "unit_of_measurement": "min"},
                last_changed=now - timedelta(minutes=3),
            ),
            "sensor.living_room_nintendo_switch_screen_time_remaining": make_state(
                "sensor.living_room_nintendo_switch_screen_time_remaining",
                "5",
                {"device_class": "duration", "unit_of_measurement": "min"},
            ),
        }
        hass, states_dict = make_fake_hass(states)
        adapter = NintendoSwitchAdapter()
        dev = get_default_device_data(
            "living_room_nintendo_switch_suspend_software",
            "switch.living_room_nintendo_switch_suspend_software",
            name="Nintendo Switch",
            device_type=DEVICE_TYPE_NINTENDO_SWITCH,
            adapter_config={
                "suspend_switch_entity": "switch.living_room_nintendo_switch_suspend_software",
                "max_screentime_entity": "number.living_room_nintendo_switch_max_screentime_today",
                "used_screentime_entity": "sensor.living_room_nintendo_switch_used_screen_time",
                "remaining_screentime_entity": "sensor.living_room_nintendo_switch_screen_time_remaining",
                "nintendo_unlock_mode": NINTENDO_UNLOCK_MODE_SYNC_LIMIT,
            },
        )

        # Native screen time & active gameplay status
        self.assertEqual(adapter.get_native_screen_time_minutes(hass, dev), 25)
        self.assertTrue(adapter.is_device_in_use(hass, dev))
        self.assertEqual(adapter.get_status_label(hass, dev), "Playing · 5m left")
        self.assertFalse(adapter.get_capabilities(dev)["supports_power_toggle"])

        # Bypassed while locked when suspend_software=off or max_screentime=30
        self.assertTrue(adapter.is_bypassed_while_locked(hass, dev))

        # Locking turns suspend_software ON, sets max_screentime_today=0, and saves previous limit=30
        cfg_updates = await adapter.async_lock(hass, dev)
        self.assertEqual(cfg_updates, {"nintendo_saved_limit": 30})
        calls = [(c.args[0], c.args[1], c.args[2]) for c in hass.services.async_call.call_args_list]
        self.assertIn(
            ("switch", "turn_on", {"entity_id": "switch.living_room_nintendo_switch_suspend_software"}),
            calls,
        )
        self.assertIn(
            ("number", "set_value", {"entity_id": "number.living_room_nintendo_switch_max_screentime_today", "value": 0}),
            calls,
        )

        # Once hardware matches locked state, bypass check is False and label is Suspended
        states_dict["switch.living_room_nintendo_switch_suspend_software"] = make_state(
            "switch.living_room_nintendo_switch_suspend_software", "on"
        )
        states_dict["number.living_room_nintendo_switch_max_screentime_today"] = make_state(
            "number.living_room_nintendo_switch_max_screentime_today", "0", {"unit_of_measurement": "min"}
        )
        self.assertFalse(adapter.is_bypassed_while_locked(hass, dev))
        self.assertEqual(adapter.get_status_label(hass, dev), "Suspended")

        # If max_screentime drifts to -1 (unlimited) while locked -> bypassed!
        states_dict["number.living_room_nintendo_switch_max_screentime_today"] = make_state(
            "number.living_room_nintendo_switch_max_screentime_today", "-1", {"unit_of_measurement": "min"}
        )
        self.assertTrue(adapter.is_bypassed_while_locked(hass, dev))

        # Reset back to 0 to test unlock modes
        states_dict["number.living_room_nintendo_switch_max_screentime_today"] = make_state(
            "number.living_room_nintendo_switch_max_screentime_today", "0", {"unit_of_measurement": "min"}
        )
        hass.services.async_call.reset_mock()

        # 1. Unlock syncing with Passable daily limit (60m > 25m used) -> sets 60
        await adapter.async_unlock(
            hass,
            dev,
            context=AdapterLockContext(effective_daily_limit=60, daily_limit_overridden_today=False),
        )
        hass.services.async_call.assert_called_with(
            "number",
            "set_value",
            {"entity_id": "number.living_room_nintendo_switch_max_screentime_today", "value": 60},
            blocking=False,
        )

        # 2. Unlock when daily limit is disabled or overridden -> sets -1 (unlimited)
        hass.services.async_call.reset_mock()
        await adapter.async_unlock(
            hass,
            dev,
            context=AdapterLockContext(effective_daily_limit=None, daily_limit_overridden_today=False),
        )
        hass.services.async_call.assert_called_with(
            "number",
            "set_value",
            {"entity_id": "number.living_room_nintendo_switch_max_screentime_today", "value": -1},
            blocking=False,
        )

        # 3. Unlock timer ("One More Show" +20m with 25m used) -> sets 45
        hass.services.async_call.reset_mock()
        await adapter.async_unlock(
            hass,
            dev,
            context=AdapterLockContext(
                effective_daily_limit=30,
                timer_mode=TIMER_MODE_UNLOCK,
                timer_remaining_minutes=20.0,
            ),
        )
        hass.services.async_call.assert_called_with(
            "number",
            "set_value",
            {"entity_id": "number.living_room_nintendo_switch_max_screentime_today", "value": 45},
            blocking=False,
        )

        # 4. Restore-previous unlock mode -> restores saved limit 30 (> 25m used)
        dev["adapter_config"]["nintendo_unlock_mode"] = NINTENDO_UNLOCK_MODE_RESTORE
        dev["adapter_config"]["nintendo_saved_limit"] = 30
        hass.services.async_call.reset_mock()
        await adapter.async_unlock(hass, dev, context=AdapterLockContext(effective_daily_limit=120))
        hass.services.async_call.assert_called_with(
            "number",
            "set_value",
            {"entity_id": "number.living_room_nintendo_switch_max_screentime_today", "value": 30},
            blocking=False,
        )

        # 5. Unlimited unlock mode -> always -1
        dev["adapter_config"]["nintendo_unlock_mode"] = NINTENDO_UNLOCK_MODE_UNLIMITED
        hass.services.async_call.reset_mock()
        await adapter.async_unlock(hass, dev, context=AdapterLockContext(effective_daily_limit=60))
        hass.services.async_call.assert_called_with(
            "number",
            "set_value",
            {"entity_id": "number.living_room_nintendo_switch_max_screentime_today", "value": -1},
            blocking=False,
        )

    async def test_pause_switch_and_power_switch_adapters(self) -> None:
        states = {
            "switch.tablet_paused": make_state("switch.tablet_paused", "off"),
            "switch.console_plug": make_state("switch.console_plug", "on"),
        }
        hass, states_dict = make_fake_hass(states)

        # Legacy network_switch alias resolves to PauseSwitchAdapter
        pause_adapter = get_adapter(DEVICE_TYPE_NETWORK_SWITCH)
        self.assertIsInstance(pause_adapter, PauseSwitchAdapter)
        pause_dev = get_default_device_data(
            "tablet_paused", "switch.tablet_paused", device_type=DEVICE_TYPE_PAUSE_SWITCH
        )
        self.assertTrue(pause_adapter.is_bypassed_while_locked(hass, pause_dev))
        await pause_adapter.async_lock(hass, pause_dev)
        hass.services.async_call.assert_called_with(
            "switch", "turn_on", {"entity_id": "switch.tablet_paused"}, blocking=True
        )
        await pause_adapter.async_unlock(hass, pause_dev, power_on=False)
        hass.services.async_call.assert_called_with(
            "switch", "turn_off", {"entity_id": "switch.tablet_paused"}, blocking=False
        )

        # PowerSwitchAdapter uses standard polarity (OFF = locked, ON = allowed)
        power_adapter = PowerSwitchAdapter()
        power_dev = get_default_device_data(
            "console_plug", "switch.console_plug", device_type=DEVICE_TYPE_POWER_SWITCH
        )
        self.assertTrue(power_adapter.is_bypassed_while_locked(hass, power_dev))
        await power_adapter.async_lock(hass, power_dev)
        hass.services.async_call.assert_called_with(
            "switch", "turn_off", {"entity_id": "switch.console_plug"}, blocking=True
        )
        hass.services.async_call.reset_mock()
        await power_adapter.async_unlock(hass, power_dev, power_on=False)
        hass.services.async_call.assert_called_with(
            "switch", "turn_on", {"entity_id": "switch.console_plug"}, blocking=False
        )

        # When auto_restore_on_unlock is False, unlock does not auto-turn-on unless power_on=True
        power_dev["adapter_config"]["auto_restore_on_unlock"] = False
        hass.services.async_call.reset_mock()
        await power_adapter.async_unlock(hass, power_dev, power_on=False)
        hass.services.async_call.assert_not_called()
        await power_adapter.async_unlock(hass, power_dev, power_on=True)
        hass.services.async_call.assert_called_with(
            "switch", "turn_on", {"entity_id": "switch.console_plug"}, blocking=False
        )

    async def test_media_player_adapter_and_telemetry(self) -> None:
        now = datetime.now(timezone.utc)
        states = {
            "media_player.living_room_tv": make_state(
                "media_player.living_room_tv",
                "playing",
                {"app_id": "com.netflix.ninja"},
            ),
        }
        hass, _ = make_fake_hass(states)
        mp_adapter = MediaPlayerAdapter()
        tv_dev = get_default_device_data(
            "living_room_tv", "media_player.living_room_tv", device_type=DEVICE_TYPE_MEDIA_PLAYER
        )
        self.assertTrue(mp_adapter.is_bypassed_while_locked(hass, tv_dev))
        self.assertEqual(mp_adapter.get_active_app(hass, tv_dev), "Netflix")
        self.assertEqual(mp_adapter.get_status_label(hass, tv_dev), "▶ Netflix")

        # Duration sensor unit parsing (minutes, hours, seconds)
        self.assertEqual(
            parse_numeric_duration_minutes(make_state("sensor.x", "25", {"unit_of_measurement": "min"})),
            25,
        )
        self.assertEqual(
            parse_numeric_duration_minutes(make_state("sensor.x", "1.5", {"unit_of_measurement": "h"})),
            90,
        )
        self.assertEqual(
            parse_numeric_duration_minutes(make_state("sensor.x", "180", {"unit_of_measurement": "s"})),
            3,
        )
        self.assertIsNone(parse_numeric_duration_minutes(make_state("sensor.x", "unavailable", {"unit_of_measurement": "min"})))

        # Companion binary_sensor (active-high, NOT inverted!)
        start = now - timedelta(minutes=30)
        hist = [
            make_state("binary_sensor.tablet_screen", "on", last_changed=start),
            make_state("binary_sensor.tablet_screen", "off", last_changed=start + timedelta(minutes=12)),
        ]
        mins, _, _ = calculate_screen_time_from_states(
            hist, start, now, entity_domain="binary_sensor", invert_switch=False
        )
        self.assertEqual(mins, 12)

    async def test_storage_in_place_migration_for_nintendo_and_eero(self) -> None:
        states = {
            "switch.living_room_nintendo_switch_suspend_software": make_state(
                "switch.living_room_nintendo_switch_suspend_software", "on"
            ),
            "number.living_room_nintendo_switch_max_screentime_today": make_state(
                "number.living_room_nintendo_switch_max_screentime_today", "30", {"unit_of_measurement": "min"}
            ),
            "sensor.living_room_nintendo_switch_used_screen_time": make_state(
                "sensor.living_room_nintendo_switch_used_screen_time", "25", {"device_class": "duration", "unit_of_measurement": "min"}
            ),
            "sensor.living_room_nintendo_switch_screen_time_remaining": make_state(
                "sensor.living_room_nintendo_switch_screen_time_remaining", "5", {"device_class": "duration", "unit_of_measurement": "min"}
            ),
            "switch.madeleine_tablet_paused": make_state("switch.madeleine_tablet_paused", "on"),
        }
        hass, _ = make_fake_hass(states)
        storage = PassableScreenTimeStorage(hass)
        # Seed pre-v2.9 storage format (both Nintendo Switch and eero stored as network_switch)
        storage._store._data = {
            "devices": {
                "living_room_nintendo_switch_suspend_software": {
                    "device_id": "living_room_nintendo_switch_suspend_software",
                    "target_entity": "switch.living_room_nintendo_switch_suspend_software",
                    "name": "Nintendo Switch Suspend software",
                    "device_type": DEVICE_TYPE_NETWORK_SWITCH,
                    "device_category": "network",
                    "icon": "mdi:tablet-ipad",
                    "track_screen_time": False,
                    "daily_limit_enabled": False,
                    "schedule_enabled": True,
                },
                "madeleine_tablet_paused": {
                    "device_id": "madeleine_tablet_paused",
                    "target_entity": "switch.madeleine_tablet_paused",
                    "name": "Madeleine's Tablet (Pause Wireless)",
                    "device_type": DEVICE_TYPE_NETWORK_SWITCH,
                    "device_category": "network",
                    "icon": "mdi:tablet-ipad",
                    "track_screen_time": False,
                    "daily_limit_enabled": False,
                },
            },
            "global_restrictions": [],
            "initial_seed_complete": True,
        }

        await storage.async_load()

        # Nintendo migrated in-place preserving device_id & discovering sibling entities
        nin = storage.get_device("living_room_nintendo_switch_suspend_software")
        self.assertEqual(nin["device_type"], DEVICE_TYPE_NINTENDO_SWITCH)
        self.assertEqual(nin["device_category"], "gaming")
        self.assertEqual(nin["icon"], "mdi:nintendo-switch")
        self.assertTrue(nin["track_screen_time"])
        self.assertTrue(nin["daily_limit_enabled"])
        self.assertEqual(
            nin["adapter_config"]["max_screentime_entity"],
            "number.living_room_nintendo_switch_max_screentime_today",
        )
        self.assertEqual(
            nin["adapter_config"]["used_screentime_entity"],
            "sensor.living_room_nintendo_switch_used_screen_time",
        )

        # Eero pause switch migrated cleanly to pause_switch keeping track_screen_time=False
        eero = storage.get_device("madeleine_tablet_paused")
        self.assertEqual(eero["device_type"], DEVICE_TYPE_PAUSE_SWITCH)
        self.assertFalse(eero["track_screen_time"])

        # Auto-detection heuristics
        self.assertEqual(
            detect_device_type(hass, "switch.living_room_nintendo_switch_suspend_software"),
            DEVICE_TYPE_NINTENDO_SWITCH,
        )
        self.assertEqual(
            detect_device_type(hass, "switch.madeleine_tablet_paused"),
            DEVICE_TYPE_PAUSE_SWITCH,
        )
        self.assertEqual(
            detect_device_type(hass, "switch.living_room_smart_plug"),
            DEVICE_TYPE_POWER_SWITCH,
        )

    async def test_engine_bonus_time_syncs_unlocked_nintendo_switch(self) -> None:
        states = {
            "switch.living_room_nintendo_switch_suspend_software": make_state(
                "switch.living_room_nintendo_switch_suspend_software", "on"
            ),
            "number.living_room_nintendo_switch_max_screentime_today": make_state(
                "number.living_room_nintendo_switch_max_screentime_today", "60", {"unit_of_measurement": "min"}
            ),
            "sensor.living_room_nintendo_switch_used_screen_time": make_state(
                "sensor.living_room_nintendo_switch_used_screen_time", "25", {"device_class": "duration", "unit_of_measurement": "min"}
            ),
        }
        hass, _ = make_fake_hass(states)
        storage = PassableScreenTimeStorage(hass)
        await storage.async_load()
        dev = get_default_device_data(
            "nintendo",
            "switch.living_room_nintendo_switch_suspend_software",
            device_type=DEVICE_TYPE_NINTENDO_SWITCH,
            adapter_config={
                "suspend_switch_entity": "switch.living_room_nintendo_switch_suspend_software",
                "max_screentime_entity": "number.living_room_nintendo_switch_max_screentime_today",
                "used_screentime_entity": "sensor.living_room_nintendo_switch_used_screen_time",
                "nintendo_unlock_mode": NINTENDO_UNLOCK_MODE_SYNC_LIMIT,
            },
        )
        dev["daily_limit_minutes"] = 60
        dev["daily_limit_enabled"] = True
        dev["locked"] = False
        await storage.async_update_device("nintendo", dev)

        engine = PassableScreenTimeEngine(hass, storage, "entry_1")
        await engine.async_reconcile_device_screen_time("nintendo")
        self.assertEqual(storage.get_device("nintendo")["screen_time_today_minutes"], 25)

        # Adding +15m bonus while unlocked syncs max_screentime_today to 75
        await engine.async_adjust_bonus_time("nintendo", delta_minutes=15)
        hass.services.async_call.assert_called_with(
            "number",
            "set_value",
            {"entity_id": "number.living_room_nintendo_switch_max_screentime_today", "value": 75},
            blocking=False,
        )


if __name__ == "__main__":
    unittest.main()
