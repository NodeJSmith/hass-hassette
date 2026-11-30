"""Entities an app instance declares through hassette's ``self.integration``, and how the platforms add them.

A declared entity belongs to one instance of an app, not to the app: it sits on the instance's own device (a
child of the app's device), is available while that instance runs, and is identified by app, instance and key.
"""

import logging
from collections.abc import Awaitable, Callable, Iterable
from enum import StrEnum
from typing import Any

from hassette_wire import AppInstance, AppSummary, DeclaredEntity, ResourceStatus
from homeassistant.const import EntityCapabilityAttribute, EntityCategory, EntityStateAttribute, Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import ChildDeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_component import DATA_INSTANCES
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util.enum import try_parse_enum

from .const import DOMAIN
from .coordinator import (
    HassetteConfigEntry,
    HassetteCoordinator,
    declarations,
    declared_unique_id,
    find_entity,
    find_instance,
    instance_identifier,
    may_add_declared,
)
from .entity import run_command

_LOGGER = logging.getLogger(__name__)

# Attribute names Home Assistant sets on every entity. HA merges extra attributes over an entity's capability
# attributes, and writes these only when the entity has a value for them, so an app attribute with one of these
# names would override or stand in for the entity's own. Latitude and longitude stay: apps set them to put an
# entity on the map. A platform adds its own names in ``owned_attributes``.
HA_OWNED_ATTRIBUTES = frozenset({*EntityStateAttribute, *EntityCapabilityAttribute}) - {
    EntityStateAttribute.LATITUDE,
    EntityStateAttribute.LONGITUDE,
}

type DeclaredEntityFactory = Callable[[HassetteCoordinator, str, AppInstance, DeclaredEntity, str], Entity]


class HassetteDeclaredEntity(CoordinatorEntity[HassetteCoordinator]):
    """An entity one app instance declares, on that instance's device.

    Available only while hassette has released app startup and the instance is running and still declares
    it, whether or not the instance is in hassette's current config (hassette takes commands for any
    running instance it tracks), and the app hasn't marked it unavailable.
    """

    _attr_has_entity_name = True
    # The attribute names Home Assistant sets on this entity, which the app's attributes can't override.
    owned_attributes: frozenset[str] = HA_OWNED_ATTRIBUTES

    def __init__(
        self,
        coordinator: HassetteCoordinator,
        app_key: str,
        instance: AppInstance,
        declared: DeclaredEntity,
        parent_device_id: str,
    ) -> None:
        super().__init__(coordinator)
        self.app_key = app_key
        self.instance_name = instance.instance_name
        self.key = declared.key
        # Not "platform": Entity uses that name for its EntityPlatform.
        self.declared_platform = declared.platform
        self.declared_name = declared.name
        self._attr_unique_id = declared_unique_id(app_key, instance.instance_name, declared.key)
        if declared.default_entity_id:
            # The entity registry keeps the entity_id of a unique_id it already has, so this applies only once.
            self.entity_id = declared.default_entity_id
        self._attr_device_info = ChildDeviceInfo(
            identifiers={(DOMAIN, instance_identifier(app_key, instance.instance_name))},
            name=instance_device_name(instance.instance_name),
            parent_device_id=parent_device_id,
        )
        # The problems with this entity's declaration already warned about, so each is logged once.
        self.warned_keys: set[str] = set()
        # Home Assistant reads the category only when it adds the entity, so a later change applies on reload.
        if declared.entity_category is not None:
            self._attr_entity_category = parse_declared_enum(
                self, EntityCategory, "entity category", declared.entity_category
            )

    @property
    def instance(self) -> AppInstance | None:
        """The instance as of the latest poll or push, or ``None`` when hassette no longer lists it."""
        app = self.coordinator.data.apps.get(self.app_key)
        return None if app is None else find_instance(app, self.instance_name)

    @property
    def declared(self) -> DeclaredEntity | None:
        """This entity's declaration as of the latest poll or push, or ``None`` when its instance no longer lists it."""
        instance = self.instance
        if instance is None:
            return None
        return find_entity(instance.entities or [], self.key, self.declared_platform)

    @property
    def name(self) -> str:
        """The declared name as of the latest poll or push, so a rename in the app follows; else the first one seen."""
        declared = self.declared
        return self.declared_name if declared is None else declared.name

    @property
    def icon(self) -> str | None:
        """The declared icon as of the latest poll or push. (Home Assistant shows a registry icon over it.)"""
        declared = self.declared
        return None if declared is None else declared.icon

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """The attributes the app last set with the value, less any Home Assistant owns (``owned_attributes``)."""
        declared = self.declared
        if declared is None or not declared.attributes:
            return None
        for name in sorted(self.owned_attributes.intersection(declared.attributes)):
            self.warn_once(f"attribute:{name}", f"attribute {name!r} belongs to Home Assistant; leaving it out")
        return {name: value for name, value in declared.attributes.items() if name not in self.owned_attributes} or None

    @property
    def available(self) -> bool:
        instance = self.instance
        if not self.coordinator.app_list_trusted or instance is None or instance.status != ResourceStatus.RUNNING:
            return False
        declared = self.declared
        return declared is not None and declared.available

    def warn_once(self, key: str, message: str) -> None:
        """Log a warning about this entity's declaration the first time ``key`` is seen."""
        if key in self.warned_keys:
            return
        self.warned_keys.add(key)
        # HA reads some properties while adding the entity, before it has an entity_id.
        _LOGGER.warning("%s: %s", self.entity_id or self.unique_id, message)

    async def run_command(self, command: Awaitable[Any], what: str) -> None:
        """Await a command for this entity, sent through the polling client: hassette answers once it is dispatched."""
        await run_command(self.coordinator, command, what, self.entity_id)


def parse_declared_enum[E: StrEnum](
    entity: HassetteDeclaredEntity, enum_cls: type[E], kind: str, value: str
) -> E | None:
    """Parse a declared value of ``enum_cls`` (``kind`` names it), or warn once and return ``None`` when HA lacks it."""
    if (parsed := try_parse_enum(enum_cls, value)) is None:
        entity.warn_once(f"{kind}:{value}", f"this Home Assistant has no {kind} {value!r}; leaving it out")
    return parsed


def instance_device_name(instance_name: str) -> str:
    """An instance's device name: its config name in sentence case (``living_room`` → "Living room")."""
    return instance_name.replace("_", " ").capitalize()


def add_declared_entities(
    entry: HassetteConfigEntry,
    add_entities: Callable[[Iterable[Entity]], None],
    platform: Platform,
    entity_class: DeclaredEntityFactory,
) -> None:
    """Add an entity for each declaration on ``platform`` in hassette's listing, now and on every later poll.

    A declaration not added yet this session is added when ``may_add_declared`` admits it. One added this
    session is added again only after its registry entry is gone (the user deleted it, or the coordinator
    removed it when its instance stopped declaring it) and its instance is in hassette's config. So a
    deleted device of an instance outside the config stays deleted, and a key declared again comes back.
    Entities are added whatever the instance's status, since hassette lists a stopped instance's declarations.
    """
    coordinator = entry.runtime_data
    registry = er.async_get(coordinator.hass)
    added: set[str] = set()

    def wanted(app: AppSummary, instance: AppInstance, declared: DeclaredEntity, unique_id: str) -> bool:
        if unique_id not in added:
            return may_add_declared(registry, app.app_key, instance, declared)
        return instance.in_current_config and registry.async_get_entity_id(platform, DOMAIN, unique_id) is None

    @callback
    def add_new() -> None:
        new: list[Entity] = []
        devices = dr.async_get(coordinator.hass)
        for app in coordinator.data.apps.values():
            # The coordinator registered the app device of every app with a declaration wanted() admits. An app
            # with no device (a departed one, or one the user deleted) has nothing wanted() can admit.
            app_device = devices.async_get_device_by_identifier((DOMAIN, app.app_key), entry.entry_id)
            if app_device is None:
                continue
            for instance, declared in declarations(app):
                if declared.platform != platform:
                    continue
                unique_id = declared_unique_id(app.app_key, instance.instance_name, declared.key)
                if not wanted(app, instance, declared, unique_id):
                    continue
                leftover = None
                if declared.default_entity_id and registry.async_get_entity_id(platform, DOMAIN, unique_id) is None:
                    leftover = leftover_state(coordinator.hass, registry, declared.default_entity_id)
                if leftover is not None and not coordinator.app_list_trusted:
                    # Removing the state acts on an app list that may be incomplete, so wait for a trusted one.
                    # Adding the entity now without the takeover would register it as <id>_2 for good.
                    continue
                added.add(unique_id)
                if leftover is not None:
                    _LOGGER.info("Removing the leftover state of %s so the declared entity can take that id", leftover)
                    coordinator.hass.states.async_remove(leftover)
                new.append(entity_class(coordinator, app.app_key, instance, declared, app_device.id))
        if new:
            add_entities(new)

    add_new()
    entry.async_on_unload(coordinator.async_add_listener(add_new))


def leftover_state(hass: HomeAssistant, registry: er.EntityRegistry, entity_id: str) -> str | None:
    """``entity_id`` if it has a state nothing owns, which a new declared entity removes to take that id; else None.

    Such a state is what ``POST /api/states`` (hassette's ``api.set_state``) leaves behind: a state with no
    registry entry and no entity writing it. An id with a registry entry or a live entity is left alone, and
    Home Assistant's usual suffixing (``<id>_2``) applies.
    """
    if hass.states.get(entity_id) is None or registry.async_is_registered(entity_id):
        return None
    component = hass.data.get(DATA_INSTANCES, {}).get(entity_id.partition(".")[0])
    if component is not None and component.get_entity(entity_id) is not None:
        return None
    return entity_id
