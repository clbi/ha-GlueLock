"""Setup and entity tests."""

from unittest.mock import patch

import pytest

from homeassistant.config_entries import ConfigEntryState
from homeassistant.components.lock import LockState
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.exceptions import HomeAssistantError

from custom_components.gluelock import api as glue_api
from custom_components.gluelock.const import API_URL

from .conftest import LOCK_ID


async def _setup(hass, entry):
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_entities(hass, config_entry, mock_events):
    await _setup(hass, config_entry)
    assert config_entry.state is ConfigEntryState.LOADED

    assert hass.states.get("lock.hemma").state == LockState.UNLOCKED
    assert hass.states.get("lock.garaget").state == LockState.LOCKED  # pressAndGo
    assert hass.states.get("sensor.hemma_battery").state == "23"
    assert hass.states.get("binary_sensor.hemma_connectivity").state == "on"
    assert hass.states.get("binary_sensor.garaget_connectivity").state == "off"
    # Header carries the API key.
    assert mock_events.mock_calls[0][3]["Authorization"] == "Api-Key test-key"


async def test_auth_error_starts_reauth(hass, config_entry, aioclient_mock):
    aioclient_mock.get(f"{API_URL}/v1/locks", status=401)
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert config_entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress()
    assert any(f["context"]["source"] == "reauth" for f in flows)


async def test_lock_operation(hass, config_entry, mock_events):
    await _setup(hass, config_entry)
    mock_events.post(
        f"{API_URL}/v1/locks/{LOCK_ID}/operations",
        json={"id": "op-1", "status": "pending"},
    )
    mock_events.get(
        f"{API_URL}/v1/locks/{LOCK_ID}/operations/op-1",
        json={"id": "op-1", "status": "completed"},
    )
    with patch.object(glue_api, "OPERATION_POLL_INTERVAL", 0):
        await hass.services.async_call(
            "lock", "lock", {ATTR_ENTITY_ID: "lock.hemma"}, blocking=True
        )
    posts = [c for c in mock_events.mock_calls if c[0] == "POST"]
    assert posts[0][2] == {"type": "lock"}


async def test_lock_operation_failure(hass, config_entry, mock_events):
    await _setup(hass, config_entry)
    mock_events.post(
        f"{API_URL}/v1/locks/{LOCK_ID}/operations",
        json={"id": "op-2", "status": "failed", "reason": "lock offline"},
    )
    with pytest.raises(HomeAssistantError, match="lock offline"):
        await hass.services.async_call(
            "lock", "unlock", {ATTR_ENTITY_ID: "lock.hemma"}, blocking=True
        )


async def test_unload(hass, config_entry, mock_events):
    await _setup(hass, config_entry)
    assert await hass.config_entries.async_unload(config_entry.entry_id)
    assert config_entry.state is ConfigEntryState.NOT_LOADED
