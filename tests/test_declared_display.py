"""Tests for how a declared entity is shown: the icon and entity category its app declares."""

from unittest.mock import MagicMock

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import ATTR_ICON, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry

from .conftest import make_declared
from .test_declared import OCCUPIED, PING, declaring, load_with, relist


def icon(hass: HomeAssistant, entity_id: str) -> str | None:
    current = hass.states.get(entity_id)
    assert current is not None
    return current.attributes.get(ATTR_ICON)


def entity_category(hass: HomeAssistant, entity_id: str) -> EntityCategory | None:
    entry = er.async_get(hass).async_get(entity_id)
    assert entry is not None
    return entry.entity_category


async def test_declared_icon_follows_the_declaration(
    hass: HomeAssistant, client: MagicMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await load_with(hass, client, config_entry, declaring(make_declared("occupied", icon="mdi:cat")))
    assert icon(hass, OCCUPIED) == "mdi:cat"

    await relist(hass, client, freezer, declaring(make_declared("occupied", icon="mdi:dog")))
    assert icon(hass, OCCUPIED) == "mdi:dog"

    await relist(hass, client, freezer, declaring(make_declared("occupied")))
    assert icon(hass, OCCUPIED) is None


@pytest.mark.parametrize(
    ("category", "expected"),
    [("config", EntityCategory.CONFIG), ("diagnostic", EntityCategory.DIAGNOSTIC), (None, None)],
)
async def test_declared_entity_category_files_the_entity(
    hass: HomeAssistant,
    client: MagicMock,
    config_entry: MockConfigEntry,
    category: str | None,
    expected: EntityCategory | None,
) -> None:
    await load_with(hass, client, config_entry, declaring(make_declared("ping", "button", entity_category=category)))

    assert entity_category(hass, PING) is expected


async def test_category_is_set_when_the_entity_is_added(
    hass: HomeAssistant, client: MagicMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """Home Assistant reads the category only then, so a re-declaration's applies on the next reload."""
    await load_with(hass, client, config_entry, declaring(make_declared("ping", "button", entity_category="config")))

    await relist(hass, client, freezer, declaring(make_declared("ping", "button", entity_category="diagnostic")))
    assert entity_category(hass, PING) is EntityCategory.CONFIG

    await hass.config_entries.async_reload(config_entry.entry_id)
    await hass.async_block_till_done()
    assert entity_category(hass, PING) is EntityCategory.DIAGNOSTIC


async def test_unknown_entity_category_is_left_out_with_a_warning(
    hass: HomeAssistant, client: MagicMock, config_entry: MockConfigEntry, caplog: pytest.LogCaptureFixture
) -> None:
    """The button is still added, as a primary entity."""
    ping = make_declared("ping", "button", entity_category="maintenance")
    await load_with(hass, client, config_entry, declaring(ping))

    assert hass.states.get(PING) is not None
    assert entity_category(hass, PING) is None
    assert "no entity category 'maintenance'" in caplog.text
