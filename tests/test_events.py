"""Event log tests."""

from datetime import timedelta

from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_capture_events

from custom_components.gluelock.const import API_URL, EVENT_GLUE

from .conftest import EVENTS, LOCK_ID, LOCKS


async def _setup(hass, entry):
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_event_sensors(hass, config_entry, mock_events):
    await _setup(hass, config_entry)

    last = hass.states.get("sensor.hemma_last_event")
    assert last.state == "local_unlock"
    assert last.attributes["user"] == "Claes"
    assert hass.states.get("sensor.garaget_last_event").state == "press_and_go"

    assert hass.states.get("sensor.hemma_last_user").state == "Claes"
    assert hass.states.get("sensor.garaget_last_user").state == "unknown"


async def test_new_events_fire_on_bus(hass, config_entry, mock_events, aioclient_mock):
    await _setup(hass, config_entry)
    fired = async_capture_events(hass, EVENT_GLUE)

    new = {"id": "e4", "eventTime": "2026-12-12T11:00:00Z", "eventType": "device",
           "device": {"id": LOCK_ID, "name": "Hemma", "type": "localUnlock",
                      "agent": {"name": "Tobias", "isCurrentUser": False}}}
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{API_URL}/v1/locks", json=LOCKS)
    aioclient_mock.get(f"{API_URL}/v1/events", json=[new, *EVENTS])

    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=61))
    await hass.async_block_till_done()

    # Only the new event fires; the ones from the first poll do not.
    assert len(fired) == 1
    assert fired[0].data["user"] == "Tobias"
    assert fired[0].data["type"] == "local_unlock"
    assert fired[0].data["lock_id"] == LOCK_ID
    assert hass.states.get("sensor.hemma_last_user").state == "Tobias"


async def test_events_failure_keeps_locks(hass, config_entry, mock_locks):
    mock_locks.get(f"{API_URL}/v1/events", status=500)
    await _setup(hass, config_entry)
    assert hass.states.get("lock.hemma") is not None
    # Falls back to the lock's own last event.
    assert hass.states.get("sensor.hemma_last_event").state == "local_unlock"
