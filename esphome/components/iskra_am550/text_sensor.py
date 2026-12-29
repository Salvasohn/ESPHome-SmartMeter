import esphome.codegen as cg
from esphome.components import text_sensor
import esphome.config_validation as cv

from . import CONF_ISKRA_AM550_ID, IskraAm550

DEPENDENCIES = ["iskra_am550"]

CONFIG_SCHEMA = cv.Schema(
    {
        cv.GenerateID(CONF_ISKRA_AM550_ID): cv.use_id(IskraAm550),
        cv.Optional("meter_time"): text_sensor.text_sensor_schema(
            entity_category="diagnostic"
        ),
    }
)


async def to_code(config):
    hub = await cg.get_variable(config[CONF_ISKRA_AM550_ID])
    if "meter_time" in config:
        var = await text_sensor.new_text_sensor(config["meter_time"])
        cg.add(hub.set_time_sensor(var))
