# 📺 Passable Smart Screen Time Engine

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/default)
[![GitHub Release](https://img.shields.io/github/v/release/GBear09/passable-smart-screen-time-engine)](https://github.com/GBear09/passable-smart-screen-time-engine/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An intelligent, unified screen time supervision, parental downtime, and device access control engine for Home Assistant. Part of the **Passable** home automation suite alongside [`passable-smart-light-engine`](https://github.com/GBear09/passable-smart-light-engine), [`passable-smart-climate-engine`](https://github.com/GBear09/passable-smart-climate-engine), and [`passable-smart-lock-engine`](https://github.com/GBear09/passable-smart-lock-engine).

Runs natively on Home Assistant Core's asynchronous engine with atomic `.storage` persistence, zero manual helper entity clutter, reboot-resilient countdown timers, daily viewing minute tracking, streaming app telemetry, and a bundled Lovelace dashboard card.

---

## ⚙️ Key Features

- **📺 Universal Media & Network Supervision**: Unified supervision across **Media Players** (Smart TVs, Android TVs, Apple TVs, webOS) and **Network Switches** (e.g. Eero Wi-Fi pause for personal tablets).
- **⏱️ Four Flexible Timer & Lockout Modes**:
  - **Allow Viewing ("One More Show")**: Temporary viewing windows (`15m`, `20m`, `30m`, `45m`, custom, or `Until HH:MM`) with optional power-on that **survive Home Assistant reboots** and auto-lock upon expiry.
  - **Temporary Lockout**: Lock immediately for `30m`, `1h`, custom, or `Until HH:MM` and auto-unlock when done.
  - **Wind-Down Countdown**: Keep an active screen unlocked for `5m–30m` to finish an episode before auto-locking.
  - **Rest-of-Day Lockout**: Lock until midnight rollover (`00:00`) without being overridden by daytime schedule transitions.
- **📅 Multi-Window Named Downtime Schedules**: Multiple named rules per device (`School Night Bedtime`, `Weekend Bedtime`, `School Hours`, etc.), circular day bubbles (`S M T W T F S`), quick day presets (`Sun–Thu`, `Mon–Fri`), weekly/bi-weekly recurrence, accurate post-midnight overnight rollover, and 1-tap **Copy to Devices**.
- **📊 Weekday/Weekend Limits, Bonus Time & Live Telemetry**: Uniform or weekday/weekend daily budgets, `+15m` bonus time, minute-by-minute tracking (`sensor.<device>_screen_time_today`), streaming app decoding, and midnight rollover.
- **🛡️ Wall-Panel Parental PIN & In-Card Setup**: Optional 4–6 digit Parental PIN protecting unlocks, timers, and settings with a 60-second unlocked grace session, plus full in-card device onboarding and global restriction management.
- **📦 Passable Suite Summary Card**: Compact, expandable wall-panel-ready card (`tiles`, `rows`, or `rings`) with an inline quick-drawer and a 4-tab Command Center popup (`Controls`, `Timers`, `Schedules`, `Activity & Setup`).
- **🎯 Streaming App Intelligence**: Automatically decodes Android TV / Google TV package IDs and webOS sources into clean brand titles (`Netflix`, `Disney+`, `YouTube`, `Prime Video`, `Plex`, `PBS KIDS`).
- **🛡️ Aggressive Lockout Enforcement**: Event-driven Python listeners intercept state bypasses immediately. If a child attempts to turn a restricted TV back on, the engine instantly forces it back off.
- **🛑 External Household Restrictions**: Integrate global household rules (e.g. *Hudson Potty Request*, *Homework Time*) with custom TTS audio announcements.
- **📦 Bundled Dashboard Card**: Serves `passable-screen-time-card.js` automatically without manual Lovelace resource registration. Includes an alias for `custom:passable-device-lockout-card` for seamless drop-in backwards compatibility.
- **🔄 1-Click Legacy Helper Migration**: Automatically detects existing `input_text.device_lockout_schedule_*` and `input_boolean.device_lockout_*` helpers and imports all devices, schedules, and states into native storage with zero manual re-entry.

---

## 📂 System Architecture

```mermaid
flowchart TD
    subgraph Inputs ["1. Configuration & Control"]
        direction TB
        UI_CFG["Native UI Config Flow<br/>(Settings -> Devices & Services)"]
        CARD["Bundled Dashboard Card<br/>(passable-screen-time-card.js)"]
        WS_API["Authenticated WebSocket API<br/>(get_data, save_device, start_timer, set_lockout)"]
        HA_SVC["Native Services<br/>(start_timer, cancel_timer, set_lockout)"]
    end

    subgraph Core ["2. Passable Smart Screen Time Engine Core"]
        direction TB
        TIMER_MGR["Async Countdown Engine<br/>- UTC persistent deadlines<br/>- Reboot-safe auto-relock<br/>- Millisecond callback precision"]
        SCHED_MGR["Downtime Schedule Evaluator<br/>- Day of week validation<br/>- Weekly & Bi-weekly recurrence<br/>- Overnight window handling"]
        TELEMETRY["Screen Time & App Tracker<br/>- Cumulative minutes accumulator<br/>- Midnight rolling reset<br/>- Package to App Name resolver"]
        ENFORCE["Enforcement & Echo Guard<br/>- Intercepts state bypasses<br/>- Immediate power-off / pause"]
    end

    subgraph Storage ["3. Secure Storage Layer (.storage/)"]
        direction TB
        JSON_STORE["Atomic Persistent JSON Store<br/>- .storage/passable_smart_screen_time_engine<br/>- Zero helper clutter"]
        MIGRATION["1-Click YAML Helper Importer<br/>(Imports legacy input_* states)"]
    end

    subgraph Devices ["4. Physical Devices Controlled"]
        direction TB
        TV["Smart TVs (media_player)<br/>- Turned OFF to lock<br/>- Active playback tracked"]
        NET["Tablets & Network Switches (switch)<br/>- Turned ON to pause Wi-Fi<br/>- Turned OFF to restore access"]
    end

    Inputs --> Core
    Core <--> Storage
    MIGRATION --> Storage
    Core --> Devices
```

---

## 📦 Installation

### Option 1: Via HACS (Recommended)

1. Open **HACS** in your Home Assistant instance.
2. Click the three dots `⋮` in the top right corner and select **Custom repositories**.
3. Paste the repository URL:
   ```text
   https://github.com/GBear09/passable-smart-screen-time-engine
   ```
4. Set the Category to **Integration** and click **Add**.
5. Locate **Passable Smart Screen Time Engine**, click **Download**, and restart Home Assistant.

---

## 🚀 Setup & Migration

### 1. Add the Integration
1. In Home Assistant, navigate to **Settings → Devices & Services**.
2. Click **Add Integration** and search for **Passable Smart Screen Time Engine**.
3. Select your target TVs (`media_player.*`) and Network Switches (`switch.*`).

### 2. 1-Click Migration from Legacy Helpers
If you previously used the Device Lockout Blueprint with `input_text` and `input_boolean` helpers:
* Go to **Developer Tools → Services** and run:
  ```yaml
  service: passable_smart_screen_time_engine.import_legacy_helpers
  ```
  *(Or click **Import Legacy Helpers** in the card settings).*
* All existing schedules, active days, and lockout states will instantly import into native storage!

---

## 🎛️ Dashboard Card Usage

The card is automatically registered as a Lovelace resource upon integration setup.

```yaml
type: custom:passable-screen-time-card
title: Screen Time
display_mode: summary # or 'full'
layout: compact       # 'compact', 'strip', 'active', 'tiles', 'rows', or 'rings'
show_header: false
show_stats_button: true
require_pin: auto     # 'auto', true, or false
hide_admin_setup: false
```

*(Note: The card also responds to `type: custom:passable-device-lockout-card` for 100% backwards compatibility).*

---

## 🛠️ Provided Entities & Services

### Global & Master Entities
* **Active Lockouts Sensor**: `binary_sensor.passable_screen_time_active_lockouts` (`on` when any device is locked, includes `locked_count`, `locked_devices`, `active_restrictions`).
* **Master Lockout Switch**: `switch.passable_master_device_lockout` (Turn ON to lock all, OFF to unlock all, Toggle to toggle all).

### Entities per Managed Device
* **Lockout Switch**: `switch.<device>_screen_time_lockout` (ON = Locked, OFF = Unlocked).
* **Schedule Switch**: `switch.<device>_screen_time_schedule` (Master schedule enable/disable).
* **Screen Time Sensor**: `sensor.<device>_screen_time_today` (Cumulative minutes watched today).
* **Active App Sensor**: `sensor.<device>_active_app` (Current app e.g. `Disney+`, `YouTube`).

### Services
* `passable_smart_screen_time_engine.toggle_all_lockouts`: Master toggle: unlocks all devices if any are locked; locks all if all are unlocked.
* `passable_smart_screen_time_engine.set_lockout`: Manually lock or unlock a device (or all devices by omitting `device_id`).
* `passable_smart_screen_time_engine.start_timer`: Start a countdown viewing window.
* `passable_smart_screen_time_engine.cancel_timer`: Cancel an active timer.
* `passable_smart_screen_time_engine.import_legacy_helpers`: Scan and import schedules from legacy helpers into `.storage`.

### Lockout Attempt Events & Card Settings
Configure lockout-attempt notifications in the card's **Command Center → Activity → Setup & PIN → Lockout Attempt Notifications** section (select specific `person.*` users, presence filter, repeat cooldown, dashboard mirroring, and per-device enable/mute).
* `passable_screen_time_lockout_attempt`: Fired (rate-limited by cooldown) when a locked device is turned on outside the 15-second post-lock grace window. Includes `device_id`, `device_name`, `locked_reason`, `active_schedule_name`, `notify_persons`, `notify_slugs`, `presence_filter`, `dashboard_mirror`, and `tag`.
* `passable_screen_time_lockout_cleared`: Fired when a locked device is unlocked, allowing automations to auto-clear stale alerts by `tag`.

---

## 👨‍👩‍👧 Part of the Passable Suite

* 💡 [**Passable Smart Light Engine**](https://github.com/GBear09/passable-smart-light-engine): Adaptive lux curve learning, presence simulation, and holiday lighting.
* 🔐 [**Passable Smart Lock Engine**](https://github.com/GBear09/passable-smart-lock-engine): Multi-door sync, temporary access timers, and keypad/biometric actor resolution.
* 🌡️ [**Passable Smart Climate Engine**](https://github.com/GBear09/passable-smart-climate-engine): Intelligent HVAC performance scorecard and comfort optimization.
* 📺 [**Passable Smart Screen Time Engine**](https://github.com/GBear09/passable-smart-screen-time-engine): Downtime schedules, viewing timers, and streaming telemetry.

---

## 📄 License

MIT License © 2026 [GBear09](https://github.com/GBear09)
