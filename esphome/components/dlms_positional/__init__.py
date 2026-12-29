"""DLMS/COSEM push telegrams whose values carry no OBIS code: map them by position."""
import esphome.codegen as cg
from esphome.components import esp32, uart
import esphome.config_validation as cv
from esphome.const import CONF_ID, CONF_RECEIVE_TIMEOUT
from esphome.core import CORE

DEPENDENCIES = ["uart"]
MULTI_CONF = True

CONF_DECRYPTION_KEY = "decryption_key"
CONF_DLMS_POSITIONAL_ID = "dlms_positional_id"
CONF_ELEMENTS = "elements"
CONF_INDEX = "index"

# Same library and version as ESPHome's dlms_meter.
DLMS_PARSER_VERSION = "2.2.2"

ns = cg.esphome_ns.namespace("dlms_positional")
DlmsPositional = ns.class_("DlmsPositional", cg.Component, uart.UARTDevice)


def key_hex(value):
    value = cv.string_strict(value).replace(" ", "")
    if len(value) != 32 or any(c not in "0123456789abcdefABCDEF" for c in value):
        raise cv.Invalid("Decryption key must be 32 hexadecimal characters")
    return value


CONFIG_SCHEMA = cv.All(
    cv.Schema(
        {
            cv.GenerateID(): cv.declare_id(DlmsPositional),
            cv.Optional(CONF_DECRYPTION_KEY): cv.sensitive(key_hex),
            # Number of elements in the telegram's structure; others are rejected.
            cv.Required(CONF_ELEMENTS): cv.int_range(min=1, max=32),
            cv.Optional(
                CONF_RECEIVE_TIMEOUT, default="1000ms"
            ): cv.positive_time_period_milliseconds,
        }
    )
    .extend(uart.UART_DEVICE_SCHEMA)
    .extend(cv.COMPONENT_SCHEMA),
    cv.only_on(["esp8266", "esp32"]),
)

FINAL_VALIDATE_SCHEMA = uart.final_validate_device_schema(
    "dlms_positional", require_rx=True
)


async def to_code(config):
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    await uart.register_uart_device(var, config)
    cg.add(var.set_elements(config[CONF_ELEMENTS]))
    cg.add(var.set_receive_timeout(config[CONF_RECEIVE_TIMEOUT].total_milliseconds))
    if CONF_DECRYPTION_KEY in config:
        cg.add(var.set_decryption_key(config[CONF_DECRYPTION_KEY]))
    if CORE.is_esp32:
        esp32.add_idf_component(name="esphome/dlms_parser", ref=DLMS_PARSER_VERSION)
    else:
        cg.add_library("esphome/dlms_parser", DLMS_PARSER_VERSION)
