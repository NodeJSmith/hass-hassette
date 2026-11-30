"""The binary sensors app instances declare."""

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import HassetteConfigEntry
from .declared import HassetteDeclaredEntity, add_declared_entities, parse_declared_enum

# Reads only coordinator data.
PARALLEL_UPDATES = 0


# dup-ignore-start: Home Assistant's platform entry point signature, the same in every platform module
async def async_setup_entry(
    hass: HomeAssistant,
    entry: HassetteConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add each binary sensor an app instance declares."""
    add_declared_entities(entry, async_add_entities, Platform.BINARY_SENSOR, HassetteDeclaredBinarySensor)
    # dup-ignore-end


class HassetteDeclaredBinarySensor(HassetteDeclaredEntity, BinarySensorEntity):
    """A binary sensor an app instance declares, on or off as the app last set it.

    A value that isn't a bool shows as unknown, with one warning per such value, rather than as off, so a
    wrong value can't pass for a real "off" that automations act on. A device class this Home Assistant
    doesn't know is left out with one warning, as for sensors.
    """

    @property
    def is_on(self) -> bool | None:
        declared = self.declared
        if declared is None or declared.value is None:
            return None
        # switch.py reads `value is True` because it counts on hassette sending a bool. The wire type allows any
        # scalar, so a value that isn't a bool shows as unknown here rather than passing for "off".
        if isinstance(declared.value, bool):
            return declared.value
        self.warn_once(
            f"value:{declared.value!r}",
            f"hassette sent {declared.value!r}, which isn't true or false; showing it as unknown",
        )
        return None

    @property
    def device_class(self) -> BinarySensorDeviceClass | None:
        declared = self.declared
        if declared is None or declared.device_class is None:
            return None
        return parse_declared_enum(self, BinarySensorDeviceClass, "device class", declared.device_class)
