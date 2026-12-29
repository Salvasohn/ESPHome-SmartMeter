import esphome.codegen as cg
from esphome.components import text_sensor
import esphome.config_validation as cv

from . import CONF_DLMS_POSITIONAL_ID, CONF_INDEX, DlmsPositional

DEPENDENCIES = ["dlms_positional"]

CONFIG_SCHEMA = text_sensor.text_sensor_schema().extend(
    {
        cv.GenerateID(CONF_DLMS_POSITIONAL_ID): cv.use_id(DlmsPositional),
        cv.Required(CONF_INDEX): cv.int_range(min=0, max=31),
    }
)


async def to_code(config):
    hub = await cg.get_variable(config[CONF_DLMS_POSITIONAL_ID])
    var = await text_sensor.new_text_sensor(config)
    cg.add(hub.add_text_sensor(config[CONF_INDEX], var))
