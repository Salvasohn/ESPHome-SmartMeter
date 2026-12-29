import esphome.codegen as cg
from esphome.components import sensor
import esphome.config_validation as cv

from . import CONF_ISKRA_AM550_ID, IskraAm550, ns

DEPENDENCIES = ["iskra_am550"]

# Key -> (unit, decimals, device class, state class). The keys name the values of
# the Value enum in iskra_am550_decoder.h.
ENERGY = "total_increasing"
POWER = "measurement"
VALUES = {
    "energy_import": ("kWh", 3, "energy", ENERGY),
    "energy_export": ("kWh", 3, "energy", ENERGY),
    "reactive_energy_import": ("kvarh", 3, "reactive_energy", ENERGY),
    "reactive_energy_export": ("kvarh", 3, "reactive_energy", ENERGY),
    "power_import": ("W", 0, "power", POWER),
    "power_export": ("W", 0, "power", POWER),
    "reactive_power_import": ("var", 0, "reactive_power", POWER),
    "reactive_power_export": ("var", 0, "reactive_power", POWER),
}

CONFIG_SCHEMA = cv.Schema(
    {
        cv.GenerateID(CONF_ISKRA_AM550_ID): cv.use_id(IskraAm550),
        **{
            cv.Optional(key): sensor.sensor_schema(
                unit_of_measurement=unit,
                accuracy_decimals=decimals,
                device_class=device_class,
                state_class=state_class,
            )
            for key, (unit, decimals, device_class, state_class) in VALUES.items()
        },
    }
)


async def to_code(config):
    hub = await cg.get_variable(config[CONF_ISKRA_AM550_ID])
    for key in VALUES:
        if key in config:
            var = await sensor.new_sensor(config[key])
            cg.add(hub.set_sensor(getattr(ns, key.upper()), var))
