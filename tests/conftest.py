"""Fixtures for Glue Lock tests."""

import pytest

from homeassistant.const import CONF_API_KEY, CONF_USERNAME
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.gluelock.const import API_URL, DOMAIN

LOCK_ID = "lock-1"
LOCKS = [
    {
        "id": LOCK_ID,
        "serialNumber": "GL05A.AL2029.0089",
        "description": "Hemma",
        "firmwareVersion": "2.5",
        "batteryStatus": 23,
        "lastLockEvent": {"eventType": "localUnlock", "eventTime": "2026-12-12T10:09:43Z"},
        "connectionStatus": "connected",
    },
    {
        "id": "lock-2",
        "serialNumber": "GL05A.AL2040.0096",
        "description": "Garaget",
        "firmwareVersion": "2.5",
        "batteryStatus": 13,
        "lastLockEvent": {"eventType": "pressAndGo", "eventTime": "2026-11-28T09:25:03Z"},
        "connectionStatus": "disconnected",
    },
]


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable custom integrations in all tests."""
    return


@pytest.fixture
def config_entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="claes@example.com",
        unique_id="claes@example.com",
        data={CONF_USERNAME: "claes@example.com", CONF_API_KEY: "test-key"},
    )


@pytest.fixture
def mock_locks(aioclient_mock):
    aioclient_mock.get(f"{API_URL}/v1/locks", json=LOCKS)
    return aioclient_mock


EVENTS = [
    {"id": "e3", "eventTime": "2026-12-12T10:13:29.64Z", "eventType": "device",
     "device": {"id": LOCK_ID, "name": "Hemma", "type": "localUnlock",
                "agent": {"name": "Claes", "isCurrentUser": True}}},
    {"id": "e2", "eventTime": "2026-12-12T08:10:26Z", "eventType": "device",
     "device": {"id": "lock-2", "name": "Garaget", "type": "pressAndGo"}},
    {"id": "e1", "eventTime": "2026-12-11T22:55:06Z", "eventType": "device",
     "device": {"id": LOCK_ID, "name": "Hemma", "type": "manualLock"}},
]


@pytest.fixture
def mock_events(mock_locks):
    mock_locks.get(f"{API_URL}/v1/events", json=EVENTS)
    return mock_locks
