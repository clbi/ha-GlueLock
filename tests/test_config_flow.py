"""Config flow tests."""

from homeassistant import config_entries
from homeassistant.const import CONF_API_KEY, CONF_PASSWORD, CONF_USERNAME
from homeassistant.data_entry_flow import FlowResultType

from custom_components.gluelock.const import API_URL, DOMAIN

USER_INPUT = {CONF_USERNAME: "Claes@Example.com ", CONF_PASSWORD: "secret"}


async def test_user_flow_creates_entry_without_password(hass, aioclient_mock):
    aioclient_mock.post(f"{API_URL}/v1/api-keys", json={"apiKey": "new-key"})
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {CONF_USERNAME: "Claes@Example.com", CONF_API_KEY: "new-key"}
    assert result["result"].unique_id == "claes@example.com"
    # The request used basic auth and asked for the right scopes.
    _, _, body, _ = aioclient_mock.mock_calls[0]
    assert set(body["scopes"]) == {"locks.read", "locks.write", "events.read"}


async def test_user_flow_invalid_auth(hass, aioclient_mock):
    aioclient_mock.post(f"{API_URL}/v1/api-keys", status=401)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}


async def test_user_flow_already_configured(hass, config_entry):
    config_entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reauth_updates_key(hass, aioclient_mock, config_entry, mock_locks):
    config_entry.add_to_hass(hass)
    aioclient_mock.post(f"{API_URL}/v1/api-keys", json={"apiKey": "fresh-key"})
    result = await config_entry.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_PASSWORD: "secret"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert config_entry.data[CONF_API_KEY] == "fresh-key"
