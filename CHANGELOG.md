# Changelog

All notable changes to **Passable Smart Screen Time Engine** will be documented in this file.

## [2.9.2] - 2026-12-25

### Fixed
- **Command Center Popup Rounded Corners & Layout Parity**: Moved modal, PIN, and confirm dialogs outside `<ha-card>`, switched dialog radii to explicit `--m3-radius-dialog` (`28px` fallback) and individual corner properties on mobile bottom sheets so corners never collapse to square `0px` under theme overrides, added `role="dialog"` / `aria-modal="true"` attributes, enabled `overscroll-behavior: contain` / `touch-action: pan-y` / `will-change`, switched `.modal-scroll-area` to `flex: 1 1 auto; min-height: 0;`, and cleared active CSS animations during swipe-down drags.

## [2.9.1] - 2026-12-21

### Changed
- **Single-Line Card Footer Strip**: Updated `.engine-footer-strip` in `passable-screen-time-card.js` to stay on a single horizontal row with horizontally scrollable chips and a compact `Controls ›` link so the Command Center link no longer wraps onto a second line.

## [2.9.0] - 2026-12-11

### Added
- **Modular Device Adapter Architecture (`adapters/`)**: Replaced binary `media_player` vs `network_switch` branching with four dedicated, capability-driven adapters:
  - `media_player` — Smart TVs & streaming boxes (`media_player.turn_off` / optional `turn_on`, app tracking).
  - `pause_switch` (backwards-compatible with `network_switch`) — Inverted Wi-Fi / router pause switches such as **eero Wi-Fi Pause** (`ON` = locked/paused, `OFF` = allowed).
  - `power_switch` — Standard smart plugs, relays, and router "Internet Allow" switches (`OFF` = locked/disabled, `ON` = enabled, with configurable `auto_restore_on_unlock`).
  - `nintendo_switch` — Full **Nintendo Switch Parental Controls** integration (`nintendo_parental_controls`).
- **Real-Time Nintendo Switch Lockout & Native Telemetry**:
  - Locking immediately turns `suspend_software` ON and sets `max_screentime_today` to `0` (snapshotting any prior positive limit).
  - Unlocking syncs `max_screentime_today` to Passable's effective daily limit (or `-1` unlimited when disabled/overridden, with optional `unlimited` and `restore_previous` modes).
  - Temporary unlock and wind-down timers (`"One More Show"`) set `max_screentime_today` to `used_minutes + timer_minutes` for an accurate on-console countdown and offline failsafe, and bonus time adjustments sync immediately.
  - Auto-discovers sibling Nintendo entities (`suspend_software`, `max_screentime_today`, `used_screen_time`, `screen_time_remaining`) via Home Assistant's Entity Registry, monitors both control entities with cloud-friendly backoff (`3 × 15s`), and reads native `used_screen_time` directly.
- **In-Place Automatic Migration**: Existing Nintendo Switch entries previously added as `network_switch` are migrated in-place to `nintendo_switch` (preserving `device_id`, HA entities, schedules, and `passable-smart-chores-engine` links).
- **Capability-Driven Card UI & Control Type Picker**: Added a **Control Type** selector and adapter-specific configuration fields (Nintendo entity links, unlock mode, smart plug auto-restore) to Add/Manage Devices in `passable-screen-time-card.js`, routed power toggles through a new `toggle_device_power` WebSocket command, and hid power toggles for devices without remote power-on.
- **Unit Tests**: Added `tests/test_adapters_and_engine.py` covering all 4 adapters, telemetry parsing, bonus sync, and in-place storage migration.

### Fixed
- **Generalized Duration Sensors & Companion Binary Sensor Polarity**: Numeric duration sensors (`min`, `h`, `s`) are now read directly as screen time across all device types, and recorder reconciliation no longer inverts active-high `binary_sensor` companion entities.

## [2.8.1] - 2026-12-07

### Fixed
- **UTF-8 Character Encoding**: Restored clean UTF-8 symbols (degree signs, bullets, dashes, arrows, and icons) after a double-encoding regression in the previous release.

## [2.8.0] - 2026-12-07

### Changed
- **Single-Line Summary Strip & detail_mode-Aware Alerts (`alert_layout`)**: Locked `.screen-time-summary-strip` main bar to a single non-wrapping line across both summary and full layouts, converted `Lock All` / `Unlock All` into a circular tonal icon button pinned right, and added `alert_layout` (`auto` | `strip` | `compact` | `badge`) for restriction/timer chips and non-wrapping `.hero-zone-title-row`.

## [2.7.0] - 2026-12-07

### ✨ Added
- **Actionable Lockout Attempt Notifications**: When a locked device is turned on while locked, the engine enforces lockout as before and emits a rate-limited `passable_screen_time_lockout_attempt` Home Assistant event carrying the card-configured recipients, presence filter, and dashboard mirroring preference (with a 15-second post-lock grace window to prevent false positives while a TV finishes powering off). Unlocking a locked device emits `passable_screen_time_lockout_cleared` to auto-dismiss stale alerts.
- **In-Card Notification Configuration (`Setup & PIN` Tab)**: Added a **Lockout Attempt Notifications** section to the Command Center's `Setup & PIN` tab for enabling/disabling alerts, selecting specific `person.*` users, choosing presence filtering (`Always` vs `Only When Home`), configuring per-device repeat cooldown (`0s`–`15m`, default `2m`), toggling Dashboard Notification Center mirroring (off by default for wall-panel safety), and muting/enabling alerts per managed device.

## [2.6.0] - 2026-12-05

### ✨ Added
- **Wide Inline Dock Layout (`layout: "dock"`)**: Designed for wide, short wall-panel sections—folds the aggregate status (`1/5 Locked`, active timer, or `N Watching`) and optional quick controls into a compact leading tile on the same horizontal row as the device tiles, cutting vertical height and eliminating empty top-bar space in kiosk mode.
- **Responsive Horizontal Device Tiles (`tile_columns`)**: Upgraded `tiles` (and `dock` / `active`) from a fixed 2-column grid to `auto-fit` horizontal columns by default, with a new `Tile Columns` selector (`Auto-Fit` or `1`–`6` columns) in the Visual Editor.

### 🐛 Fixed
- **Rings Layout Text Overflow**: Replaced the small text inside the `44×44px` SVG ring in `rings` layout with the device's category icon and moved the duration/status readout (`2h 26m · Open`) below the device name so longer durations no longer overflow the ring.

## [2.5.0] - 2026-12-05

### ✨ Added
- **Controls & Command Center Visibility (`admin_visibility` & `admin_users`)**: Added a Wall Panel & Access Control dropdown to the card's Visual Editor (`Everyone`, `Home Assistant Admins Only`, `Selected Users Only`, `Hidden (Always Kiosk)`) with a per-user toggle checklist when `Selected Users Only` is chosen.
- **Display-Only Kiosk Mode**: When the current user does not have control access, all device layouts (`rings`, `tiles`, `rows`, `compact`, `strip`, `active`) and summary/footer strips switch to a clean, read-only status view — displaying live lock states, active timers, and screen time totals while hiding and disabling all lockout toggles, quick drawers, restriction buttons, and Command Center popups.

## [2.2.0] - 2026-12-01

### ✨ Material 3 Expressive (M3E) Design Overhaul
- **M3E Token & Surface Hierarchy**: Added full Material 3 Expressive `--m3-*` design tokens (`--m3-surface-low` through `--m3-surface-highest`, accent roles, harmonized semantic/wind-down tones via `color-mix()`, shape scale, spring motion curves, state layers, and focus rings), updating `ha-card` to `--m3-radius-card` and `--m3-surface-low`.
- **Custom M3 Basic Confirmation Dialog**: Replaced `window.confirm()` in `_deleteDevice()` with an in-Shadow-DOM M3 Basic Confirmation Dialog (`28px` radius, `--m3-surface-high`, pill Cancel text button + filled error Remove button, `Escape` key and scrim dismissal).
- **Leading-Left Dialog Close Button & Scroll Lock Fix**: Moved the `40×40px` circular `.close-button` to the leading left of both the **Screen Time Command Center** and **Parent PIN Required** modal headers, and fixed background scroll locking inside `_runProtectedAction()` when the PIN modal opens.
- **Theme-Adaptive Surfaces & Accessibility**: Replaced `--secondary-background-color` on neutral tiles/tracks/tabs and removed `#1c1c1e` and `#fff` fallbacks across the card and Visual Editor; added `getGridOptions()`, upgraded icon/lock touch targets (`34–40px`), `:active` corner-radius morphing, `28px 28px 0 0` mobile bottom sheet with `32×4px` drag handle, `:focus-visible` focus rings, and `@media (prefers-reduced-motion: reduce)`.

## [2.1.0] - 2026-11-24

### ✨ Added
- **Trimmed-Down Wall-Panel Summary Layouts** (`compact`, `strip`, `active`):
  - **`compact`** *(New Default)*: Collapses all managed screens into a single Passable Hero Summary Tile showing aggregate lock/active status, highest-priority badge, total daily time or next timer, 1-tap `Lock All`/`Unlock All` button, inline `N Screens ▾` expander, and Command Center launcher.
  - **`strip`**: Ultra-slim single-line status bar (~44px) with expandable `All` drawer, timer badge, `Lock`/`Unlock` toggle, and Command Center access.
  - **`active`**: Dynamically displays tiles only for screens currently active or running a timer, hiding idle/off devices on the main dashboard.
- **Inline Drawer Drill-Down**: Tapping any device row inside the expanded `"all"` drawer now drills directly into that device's quick-timer and lockout drawer, with a `← All` button to jump back.

## [2.0.0] - 2026-11-24

### ✨ Added & Redesigned (Passable Suite Summary Card & Command Center)
- **Passable Suite Design System Parity**: Completely redesigned `passable-screen-time-card.js` to match the Passable HVAC, Smart Lighting, and Vehicle cards with a wall-panel-ready compact Summary Mode (`display_mode: "summary"`) and optional embedded full view (`display_mode: "full"`).
- **Summary Strip & Three Compact Device Layouts**:
  - Top summary strip showing lock/watch counts, next active timer countdown, active household restriction pills, 1-tap `Lock All` / `Unlock All`, Activity shortcut, and Command Center launcher.
  - Selectable device layouts: **2-Column Tiles** (`tiles`), **Stacked Rows** (`rows`), and **Circular Progress Rings** (`rings` with tap-to-expand and hold-to-lock).
- **Inline Expandable Quick-Drawer**: Tap any device tile (or the summary strip count pill) to expand quick controls directly inside the card: `Lock Now` / `Unlock`, `Lock 30m`, `Lock 1h`, `Rest of Day`, `Allow 15m / 20m / 30m / 45m`, `Wind-Down 5m / 10m / 15m`, `+15m Limit` bonus, Power/Wi-Fi toggle, and active timer controls (`+5m`, `+15m`, `Cancel`).
- **4-Tab Command Center Modal** (`Controls`, `Timers`, `Schedules`, `Activity & Setup`):
  - **All 4 Timer & Instant Lockout Modes**: Temporary Viewing (`unlock`), Temporary Lockout (`lock` for `N` min/hrs or `until_time`), Wind-Down Countdown (`wind_down` before auto-lock), and Rest-of-Day Lockout (`rest_of_day` clearing at midnight). Supports single devices or `All Screens`.
  - **Multi-Window Named Schedules**: Configure multiple named downtime rules per device with starter templates (`School Night Bedtime`, `Weekend Bedtime`, `School Hours`, `Dinner Time`), day-group presets (`Sun–Thu`, `Mon–Fri`, `Fri–Sat`), overnight badge, bi-weekly cycle selector, and 1-tap **Copy to Devices**.
  - **Weekday / Weekend Daily Limits & Bonus Time**: Split daily budgets (`Mon–Fri` vs `Sat–Sun`) and grant `+15m` today-only bonus minutes without altering base limits.
  - **In-Card Device Onboarding & Wall-Panel Parental PIN**: Add/remove managed devices, customize icons/categories, manage global household restrictions, and protect wall-panel unlocks, timers, and settings with a salted SHA-256 4–6 digit Parental PIN (`60s` grace session).
- **Real-Time WebSocket Push Subscription**: Added `passable_smart_screen_time_engine/subscribe` with 150ms debounced snapshots and dynamic HA entity registration (`SIGNAL_DEVICE_ADDED`).

### 🐛 Fixed
- **Overnight Schedule Weekday Rollover**: Fixed overnight schedule evaluation (`start > end`, e.g., `20:00–07:00`) so post-midnight hours (`00:00–07:00`) correctly check yesterday's scheduled weekday and bi-weekly cycle.
- **Daily Limit Re-Lock Loop**: Devices manually unlocked at their daily limit or running an active viewing/wind-down timer no longer re-lock 60 seconds later during the periodic minute check.
- **Device Deletion & Options Sync**: Deleting or adding devices from the dashboard card now syncs `ConfigEntry.options` cleanly so deleted devices never reappear after a Home Assistant restart.

## [1.4.5] - 2026-11-02

### 🐛 Fixed
- **Prevent Unintended Device Purging and Schedule Resets on Restart**:
  - Restricted the startup speaker and Music Assistant player cleanup routine exclusively to `media_player.` entities. Network switches and pause switches (`switch.*`) are now strictly excluded from speaker validation.
  - Replaced loose substring checks (`"_ma"`) with targeted boundary matching (`target.endswith("_ma")`, `"_ma_" in target`). Previously, any switch or media player containing `_ma` anywhere in its slug (such as `_madeleine`, `_master_bedroom`, or `_main`) was falsely classified as a Music Assistant speaker, deleted from storage on startup, and re-created with default schedule parameters (`08:00 -> 20:00`, all 7 days).
  - Applied the same bounded checks to legacy helper import filtering in `async_import_legacy_helpers()`.

## [1.4.4] - 2026-10-15

### 🛡️ Lockout Enforcement & State Stability
- **Eliminated Rapid Power-Cycle Bounce on Smart TVs**:
  - Increased active lockout retry verification interval from 4.0s to 8.0s (`delay_seconds = 8.0`). Devices that take several seconds to transition and report standby over network protocols (such as Sony Bravia TVs using `androidtv_remote`) no longer receive premature toggle commands while shutting down.
  - Implemented a 6.0-second command cooldown (`_last_enforce_time`) per device to prevent rapid re-triggering of power commands.
  - Hardened `_async_handle_device_state_change` to guard against attribute-only updates (volume, audio formats, source) when the device state is already active, preventing cancellation and bouncing of in-flight enforcement tasks.
  - Guarded the 60-second periodic watchdog against spawning redundant enforcement tasks when a lockout verification loop is already actively running.

## [1.4.3] - 2026-10-12

### 🛡️ Anti-Bypass & Reliability Fortifications
- **Anti-Bypass Protection (Rapid Power-Cycling Workaround)**: Implemented a persistent retry and verification loop when enforcing device lockouts on media players and network switches. Rapidly turning a TV or device on and off no longer bypasses lockouts:
  - If a locked device transitions to an active state, the engine launches an active verification loop that checks the device state and re-asserts `turn_off` (or pause) every 4 seconds for up to 10 attempts until confirmed inactive.
  - Added a 2-second post-inactivation verification check to ensure the device remains powered off and does not immediately bounce back on.
  - Eliminated single-shot dropped events caused by static enforcing sets; state transitions are now smoothly debounced while instantly firing on re-activation.
- **Lockout Watchdog in Minute Check**: Added an active state watchdog during each 60-second periodic cycle. If a locked device is detected active, the engine immediately launches enforcement.
- **Instant Clean Cancellation on Unlock & Timers**: When a parent explicitly unlocks a device or starts a "One More Show" countdown timer, all background enforcement verification tasks are immediately cancelled, ensuring seamless and unhindered viewing.

## [1.4.2] - 2026-10-07

### 🐛 Fixed & Improved
- **Manual Unlock Override During Active Downtime Windows**: When a parent manually unlocks a device during scheduled downtime (via the dashboard card or the Home Assistant lockout switch), the schedule engine now recognizes this explicit action and preserves the unlocked state with a `manual_unlock_override` flag instead of re-locking the device on the next 60-second minute check. The override is automatically reset once the scheduled downtime window concludes (or if the device is manually locked again), ensuring normal schedule operations resume for the next schedule cycle.
- **Auto-Unlock When Downtime Schedule Is Disabled**: Disabling the schedule engine for a device that was locked by schedule now immediately evaluates and releases the lockout.
- **Immediate State Persistence on Card Drawer Toggles**: Toggling "Enable Schedule", "Track Screen Time", or "Daily Screen Time Limit" in the device drawer now takes immediate effect and updates backend storage without requiring the user to tap "Save Changes". The "Save Changes" button remains dedicated to saving draft numeric and schedule schedule parameters (times, days, limits).
- **Immediate Evaluation on Home Assistant Schedule Switch**: Toggling `switch.<device>_schedule_engine` in Home Assistant now immediately evaluates schedules across the integration.

## [1.4.1] - 2026-10-07

### 🐛 Fixed
- **Prevent Unwanted Auto-Power-On When Unlocking Screens**: Fixed an issue where unlocking a TV or media player from the dashboard card or settings drawer passed `power_on = true`, automatically sending `media_player.turn_on` to the hardware. Unlocking now cleanly permits viewing access (`power_on = false`) without forcing the physical display on, preventing unexpected screen activations and hardware power desync issues. Dedicated power toggle buttons remain available on the card for intentional power control.
- **Network Switches Retain Auto-Unpause**: Unlocking devices controlled via network switches (such as Wi-Fi pause switches) continues to automatically unpause internet access upon unlock.

## [1.4.0] - 2026-10-06

### ✨ Added
- **Device Controls & Sensors on Integration Hub Page**: All individual device controls (`switch.<device>_lockout`, `switch.<device>_schedule`) and diagnostic sensors (`sensor.<device>_screen_time_today`, `sensor.<device>_active_app`) are now bound directly to the main `Passable Smart Screen Time Engine` device page in Home Assistant (`DeviceInfo(identifiers={(DOMAIN, "hub")})`). Users can view and control all devices directly from the Home Assistant integration device settings.
- **Configurable Daily Limit Toggle**: Added a per-device `daily_limit_enabled` setting. Users can now disable daily screen time limits individually for devices without enforcing an arbitrary limit, while still retaining scheduled downtime and manual lockout capabilities.
- **Track Screen Time Toggle for Router / Network Switches**: Added a `track_screen_time` toggle per device. For devices controlled via Wi-Fi pausing (e.g. Eero router pause switches), the engine defaults `track_screen_time` to `false`, preventing false active screen time accumulation when the router switch is unpaused while the device is sleeping.
- **Support for Dedicated Screen Time Entities**: Added support for an optional `screen_time_entity` (such as a Home Assistant Companion App sensor) to monitor physical screen time independently of the network power/pause switch.

### 🎨 UI & Card Improvements
- **Default Collapsed Menus in Edit Drawer**: When opening a device's settings drawer in `passable-screen-time-card`, all accordion sections (Screen Time Limits, Viewing Timer, Downtime Schedule) now start collapsed by default to conserve screen real estate.
- **Removed Redundant Header Badge**: Removed the `"SCREEN TIME HUB"` badge from the card header for a cleaner, modern look.
- **Dynamic 24-Hour Timeline & Activity Filtering**: Devices with screen time tracking disabled (`track_screen_time: false`) are cleanly excluded from the 24-hour timeline and activity logs, preventing clutter.
- **Unlimited Usage Display**: When daily limits are disabled, the device tile and drawer display the current usage cleanly as `(Unlimited)` rather than calculating against a fictitious limit.

## [1.3.0] - 2026-10-06

### ✨ Added
- **Recorder-Backed Screen Time Telemetry**: Integrated directly with Home Assistant Recorder (`state_changes_during_period`) to accurately reconcile and backfill cumulative active screen time and streaming apps used today. Screen time stats now reliably survive restarts, reloads, and manual migrations instead of relying on a volatile runtime counter.
- **Downtime Schedule Auto-Unlock**: Enhanced the schedule evaluation engine to automatically release device lockouts when scheduled downtime ends, while tracking schedule lock origin (`locked_by_schedule`) so manual parent lockouts outside schedule hours remain locked.
- **Automatic Network Switch Unpause**: When devices controlled via network switches (such as tablet wireless pause switches) are unlocked, the integration automatically issues `switch.turn_off` to restore Wi-Fi access immediately.
- **Reconcile Screen Time Service**: Added `passable_smart_screen_time_engine.reconcile_screen_time` service for on-demand or automated history synchronization.

### 🐛 Fixed
- **Persistent Screen Time Across Imports**: Fixed an issue where running legacy helper migration or updating devices would overwrite accumulated minutes with zero. Existing telemetry (`screen_time_today_minutes`, `apps_used_today`, `screen_time_date`, and `locked_by_schedule`) is now strictly preserved.
- **Accurate Active Media Player Detection**: Expanded active state evaluation beyond `"on"` to also include `"playing"`, `"idle"`, and `"paused"` states, preventing screen time gaps when pausing media.

## [1.2.0] - 2026-10-05

### ✨ Added & Redesigned (Smart Lock Engine Design Parity)
- **Unified Design System**: Completely rebuilt `passable-screen-time-card.js` with the exact visual styling, colors, CSS variables, and layout structure of the Passable Smart Lock Engine card (`passable-lock-manager-card.js`).
- **Hero Device Cards (`.doors-grid` & `.door-card`)**:
  - Colored left-border accents: Green (`var(--success-color, #4caf50)`) for permitted viewing, Orange (`var(--warning-color, #ff9800)`) for restricted screen time.
  - Circular icon wrapper (`.door-icon-wrapper`) with TV/tablet icons and power active glow indicator.
  - Telemetry sublines showing today's screen time, active streaming app badges, and daily limit progress bars.
  - Header pills matching smart lock diagnostics: Countdown timer pills (`.battery-pill.warning`) and daily screen time status pills (`.battery-pill.good`/`.warning`/`.critical`).
  - Full-width `.door-toggle-btn.btn-locked` and `.btn-unlocked` action buttons with dedicated icon boxes, bold action labels ("Restricted (Locked)" / "Permitted (Unlocked)"), and intuitive sub-labels.
  - Quick secondary action buttons for immediate device power toggle and settings drawer access.
- **Card Header & Global Status**:
  - Engine badge (`.engine-badge.native`) labeled `SCREEN TIME HUB`.
  - Global status pill (`.status-pill.locked` / `.status-pill.unlocked`) showing real-time restricted device counts.
  - Master action button (`.lock-all-btn`) to permit or restrict all screens with a single tap.
- **Household Restrictions Section**: Interactive restriction pills with glowing status indicators for active downtime/bedtime automations.
- **24-Hour Screen Time Activity Breakdown (`.activity-section`)**:
  - Timeline filter pills to switch between "All Screens" and individual devices.
  - Continuous device usage bars comparing screen time against configured daily limits.
  - Collapsible recent activity feed (`.activity-expand-bar` and `.event-feed-container`) tracking streaming applications, lockout state changes, and timer sessions.
- **Enhanced Edit Drawer**:
  - Modern header with back button and real-time status.
  - Live timer banner with active countdown and one-tap cancellation.
  - Material 3 switches (`.toggle-switch` & `.toggle-knob`) for manual lockout and power control.
  - Collapsible accordion sections (`.section`) for Screen Time Limits, Viewing Timer ("One More Show" with presets), Downtime Schedule (with circular day chips and bi-weekly recurrence), and Device Management.
- **Visual Dashboard Editor**: Added `passable-screen-time-card-editor` for visual configuration in the Lovelace UI.

## [1.1.2] - 2026-10-05

### 🐛 Fixed
- **Synchronized Entity Removals in Options Flow**: Deselecting devices in the integration options flow now properly and permanently removes them from `.storage` and automatically cleans up their associated entities from Home Assistant's Entity Registry.
- **Strict Speaker & Virtual Player Exclusion**: Filtered out all `device_class: speaker`, `mass_player_type`, and virtual Music Assistant entities during legacy helper migration to prevent unwanted audio players (e.g. Master Bedroom Speaker MA, Living Room TV MA) from being mapped instead of actual televisions.
- **Standardized Canonical Device Keying**: Standardized internal device IDs by target entity slug (`living_room_tv_2`, `office_tv_2`, `master_bedroom_tv`) across both legacy migration and manual selection, eliminating duplicate tiles.
- **Automatic Migration & Duplicate Sanitization**: On load, `.storage` automatically identifies and purges stale speaker entries and duplicate device keys targeting the same hardware device.
- **Orphan Entity Cleanup on Reload**: When managed devices are removed, any lingering entities in Home Assistant are automatically deregistered from the Entity Registry.
- **Guarded Helper Auto-Import**: Auto-import now runs only once on initial setup so subsequent configuration reloads never resurrect previously deleted devices.

### ✨ Added
- **Delete Device Action & Service**: Added `passable_smart_screen_time_engine.delete_device` service action and WebSocket command `passable_smart_screen_time_engine/delete_device` for 1-click device removal.
- **Card UI Device Removal**: Added "Remove Device from Engine" button to the card's edit dialog to delete devices directly from the Lovelace card.


## [1.1.1] - 2026-10-05

### 🐛 Fixed
- **Resolved 500 Internal Server Error**: Fixed missing `SIGNAL_STORAGE_UPDATED` in `const.py` which caused an `ImportError` when loading `binary_sensor.py` during entry setup.
- **Smart Target Entity Resolution**: Enhanced `async_import_legacy_helpers` to prioritize actual smart TVs over speakers and virtual MA players, correctly mapping TV hardware entities.
- **Robust Config Flow Initialization**: Fixed options flow base class inheritance and added graceful fallback handling.
- **Flexible Setup Ingestion**: Enabled automated helper importing even when no initial entities are manually selected in the setup dialog.

## [1.1.0] - 2026-10-05

### ✨ Added
- **Native Active Lockouts Sensor**: Added `binary_sensor.passable_screen_time_active_lockouts` (`Active Device Lockouts`) reporting collective lockout status and rich attributes (`locked_count`, `locked_devices`, `locked_device_names`, `all_locked`, `active_restrictions`).
- **Master Device Lockout Switch**: Added `switch.passable_master_device_lockout` to lock, unlock, or toggle all managed devices simultaneously without requiring custom scripts.
- **Master Toggle Service**: Added `passable_smart_screen_time_engine.toggle_all_lockouts` service action for easy 1-touch dashboard automation.
- **Automated Setup Migration Checkbox**: Added `import_helpers` boolean selector in config flow and options flow to automatically import existing schedules upon initial setup.
- **Friendly Configuration Flow Descriptions**: Added comprehensive `strings.json` and `translations/en.json` explaining each setting, supported entity types (`media_player` TVs, `switch` Eero pauses), and human-friendly labels.
- **Component Brand Assets**: Bundled `icon.png`, `logo.png`, and `brand/` assets directly inside `custom_components/passable_smart_screen_time_engine/` so Home Assistant's "Add Integration" brand picker displays the official icon.

## [1.0.0] - 2026-10-05

### ✨ Added
- Initial release of **Passable Smart Screen Time Engine**.
- **Universal Multi-Device Support**: Unified supervision across Smart TVs (`media_player`) and Personal Tablets / Network Switches (`network_switch` / Eero Wi-Fi pause).
- **Persistent Countdown Timers ("One More Show")**: Temporary viewing windows (`15m`, `20m`, `30m`, `45m`, custom) with millisecond-precision UTC deadline tracking that survives Home Assistant reboots and automatically relocks / powers off devices.
- **7-Day Schedule Engine**: Weekly and bi-weekly downtime schedules with multi-day circular chips (`S M T W T F S`) and overnight time span evaluation.
- **Live Screen Time Telemetry**: In-memory cumulative minute tracking (`sensor.<dev>_screen_time_today`) with automatic midnight rolling reset.
- **Streaming App Intelligence**: Translates Android TV / Google TV package IDs and webOS sources into clean brand titles (`Netflix`, `Disney+`, `YouTube`, `Prime Video`, `Plex`, `PBS KIDS`).
- **Atomic `.storage` Persistence**: Zero helper clutter—eliminates `input_boolean`, `input_text`, and `timer` entities in favor of secure Home Assistant internal storage.
- **1-Click Legacy Helper Migration**: Built-in automated importer to ingest existing `input_text.device_lockout_schedule_*` and `input_boolean.device_lockout_*` helpers with zero manual re-entry.
- **Bundled Next-Gen Dashboard Card**: Includes `passable-screen-time-card.js` with smart lock visual styling, circular day bubbles, and an alias for `custom:passable-device-lockout-card` for instant backwards compatibility.
