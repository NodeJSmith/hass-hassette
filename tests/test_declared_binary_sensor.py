"""Tests for the binary sensors app instances declare."""

from unittest.mock import MagicMock

import pytest
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry

from .conftest import make_declared
from .test_declared import declaring, load_with, state

PARKED = "binary_sensor.motion_lights_living_room_parked"


@pytest.mark.parametrize(("value", "expected"), [(True, STATE_ON), (False, STATE_OFF), (None, STATE_UNKNOWN)])
async def test_binary_sensor_shows_the_declared_value(
    hass: HomeAssistant, client: MagicMock, config_entry: MockConfigEntry, value: bool | None, expected: str
) -> None:
    await load_with(hass, client, config_entry, declaring(make_declared("parked", "binary_sensor", value=value)))

    assert state(hass, PARKED) == expected
    entry = er.async_get(hass).async_get(PARKED)
    assert entry is not None
    assert entry.unique_id == "motion_lights-living_room-parked"


@pytest.mark.parametrize("value", ["on", "true", 1, 0, 1.0])
async def test_value_that_isnt_a_bool_is_unknown_with_a_warning(
    value: str | int | float,
    hass: HomeAssistant,
    client: MagicMock,
    config_entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A wrong value shows as unknown, not as an "off" that automations would act on. 1 and 0 aren't bools either."""
    await load_with(hass, client, config_entry, declaring(make_declared("parked", "binary_sensor", value=value)))

    assert state(hass, PARKED) == STATE_UNKNOWN
    assert f"{value!r}, which isn't true or false" in caplog.text


@pytest.mark.parametrize(("device_class", "expected"), [("occupancy", "occupancy"), ("plasma", None)])
async def test_binary_sensor_shows_the_declared_device_class_and_attributes(
    hass: HomeAssistant,
    client: MagicMock,
    config_entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
    device_class: str,
    expected: str | None,
) -> None:
    """A device class this Home Assistant lacks is left out with a warning, and the binary sensor still works."""
    parked = make_declared("parked", "binary_sensor", value=True, device_class=device_class, attributes={"bay": 2})
    await load_with(hass, client, config_entry, declaring(parked))

    current = hass.states.get(PARKED)
    assert current is not None
    assert (current.state, current.attributes.get("device_class"), current.attributes["bay"]) == (STATE_ON, expected, 2)
    assert ("no device class 'plasma'" in caplog.text) == (expected is None)


async def test_binary_sensor_is_unavailable_while_its_instance_is_stopped(
    hass: HomeAssistant, client: MagicMock, config_entry: MockConfigEntry
) -> None:
    parked = make_declared("parked", "binary_sensor", value=True)
    await load_with(hass, client, config_entry, declaring(parked, status="stopped"))

    assert state(hass, PARKED) == STATE_UNAVAILABLE
