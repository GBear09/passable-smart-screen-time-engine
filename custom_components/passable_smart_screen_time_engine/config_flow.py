"""Config flow for Passable Smart Screen Time Engine."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector
import voluptuous as vol

from .adapters import (
    detect_device_type,
    discover_nintendo_entities,
    resolve_nintendo_device_name,
)
from .const import (
    CONF_DEVICES,
    CONF_GLOBAL_RESTRICTIONS,
    DEFAULT_DAILY_LIMIT,
    DEVICE_TYPE_NINTENDO_SWITCH,
    DOMAIN,
    NINTENDO_UNLOCK_MODE_SYNC_LIMIT,
)
from .storage import get_default_device_data

_LOGGER = logging.getLogger(__name__)


class PassableScreenTimeConfigFlow(
    config_entries.ConfigFlow, domain=DOMAIN
):
    """Handle a config flow for Passable Smart Screen Time Engine."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial setup step."""
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")

        if user_input is not None:
            return self.async_create_entry(
                title="Passable Smart Screen Time Engine",
                data=user_input,
            )

        # Default multi-select entities
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_DEVICES, default=[]
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain=["media_player", "switch", "number"],
                        multiple=True,
                    )
                ),
                vol.Optional(
                    CONF_GLOBAL_RESTRICTIONS, default=[]
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain=["input_boolean", "group"],
                        multiple=True,
                    )
                ),
                vol.Optional(
                    "import_helpers", default=True
                ): selector.BooleanSelector(),
            }
        )

        return self.async_show_form(step_id="user", data_schema=schema)

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        """Get options flow handler."""
        return PassableScreenTimeOptionsFlow(config_entry)


class PassableScreenTimeOptionsFlow(config_entries.OptionsFlow):
    """Handle options flow to add/remove devices and restrictions."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Initialize options flow."""
        super().__init__()
        self._config_entry = config_entry

    @property
    def config_entry(self) -> config_entries.ConfigEntry:
        """Return the config entry."""
        return self._config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage devices and settings."""
        engine = self.hass.data.get(DOMAIN, {}).get(self.config_entry.entry_id)
        if not engine:
            return self.async_abort(reason="single_instance_allowed")

        if user_input is not None:
            # Sync devices in storage
            selected_entities = set(user_input.get(CONF_DEVICES, []))
            current_devices = engine.storage.get_all_devices()

            # 1. Remove devices that were unselected by the user
            for dev_id, dev_data in list(current_devices.items()):
                target = dev_data.get("target_entity")
                if target not in selected_entities:
                    await engine.async_remove_device_and_cleanup(dev_id)

            # 2. Add newly selected devices
            existing_targets = {
                d.get("target_entity"): dev_id
                for dev_id, d in engine.storage.get_all_devices().items()
            }
            for entity_id in selected_entities:
                if entity_id not in existing_targets:
                    dev_id = entity_id.split(".", 1)[-1]
                    dev_type = detect_device_type(self.hass, entity_id)
                    adapter_cfg: dict[str, Any] = {}
                    if dev_type == DEVICE_TYPE_NINTENDO_SWITCH:
                        adapter_cfg = {
                            k: v
                            for k, v in discover_nintendo_entities(
                                self.hass, entity_id
                            ).items()
                            if v
                        }
                        adapter_cfg["nintendo_unlock_mode"] = (
                            NINTENDO_UNLOCK_MODE_SYNC_LIMIT
                        )
                    state_obj = self.hass.states.get(entity_id)
                    nintendo_name = (
                        resolve_nintendo_device_name(self.hass, entity_id)
                        if dev_type == DEVICE_TYPE_NINTENDO_SWITCH
                        else None
                    )
                    name = nintendo_name or (
                        state_obj.attributes.get("friendly_name")
                        if state_obj
                        else dev_id.replace("_", " ").title()
                    )
                    payload = get_default_device_data(
                        dev_id,
                        entity_id,
                        name=name,
                        device_type=dev_type,
                        adapter_config=adapter_cfg,
                    )
                    await engine.storage.async_update_device(dev_id, payload)

            # Update restrictions while preserving custom name/icon metadata
            existing_meta = {
                r.get("entity"): r
                for r in engine.storage.get_global_restrictions()
                if r.get("entity")
            }
            restrictions = []
            for ent in user_input.get(CONF_GLOBAL_RESTRICTIONS, []):
                meta = existing_meta.get(ent, {})
                item: dict[str, Any] = {"entity": ent}
                if meta.get("name"):
                    item["name"] = meta["name"]
                if meta.get("icon"):
                    item["icon"] = meta["icon"]
                restrictions.append(item)
            await engine.storage.async_update_global_restrictions(restrictions)

            if user_input.get("import_helpers"):
                await engine.storage.async_import_legacy_helpers()

            engine.async_rebuild_device_listeners()
            await engine.async_evaluate_schedules()

            return self.async_create_entry(title="", data=user_input)

        # Pre-fill currently tracked entities
        current_devices = engine.storage.get_all_devices()
        current_entities = [
            d.get("target_entity")
            for d in current_devices.values()
            if d.get("target_entity")
        ]
        current_restrictions = [
            r.get("entity")
            for r in engine.storage.get_global_restrictions()
            if r.get("entity")
        ]

        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_DEVICES, default=current_entities
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain=["media_player", "switch", "number"],
                        multiple=True,
                    )
                ),
                vol.Optional(
                    CONF_GLOBAL_RESTRICTIONS, default=current_restrictions
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain=["input_boolean", "group"],
                        multiple=True,
                    )
                ),
                vol.Optional(
                    "import_helpers", default=False
                ): selector.BooleanSelector(),
            }
        )

        return self.async_show_form(step_id="init", data_schema=schema)
