"""Iskra AM550 (Wiener Netze). The decoding is in iskra_am550_decoder.h."""
import esphome.codegen as cg
from esphome.components import esp32, uart
import esphome.config_validation as cv
from esphome.const import CONF_ID, CONF_RECEIVE_TIMEOUT
from esphome.core import CORE

DEPENDENCIES = ["uart"]
MULTI_CONF = True

CONF_DECRYPTION_KEY = "decryption_key"
CONF_ISKRA_AM550_ID = "iskra_am550_id"

# Same library and version as ESPHome's dlms_meter.
DLMS_PARSER_VERSION = "2.2.2"

ns = cg.esphome_ns.namespace("iskra_am550")
IskraAm550 = ns.class_("IskraAm550", cg.Component, uart.UARTDevice)


def key_hex(value):
    value = cv.string_strict(value).replace(" ", "")
    if len(value) != 32 or any(c not in "0123456789abcdefABCDEF" for c in value):
        raise cv.Invalid("Decryption key must be 32 hexadecimal characters")
    return value


CONFIG_SCHEMA = cv.All(
    cv.Schema(
        {
            cv.GenerateID(): cv.declare_id(IskraAm550),
            cv.Optional(CONF_DECRYPTION_KEY): cv.sensitive(key_hex),
            cv.Optional(
                CONF_RECEIVE_TIMEOUT, default="1000ms"
            ): cv.positive_time_period_milliseconds,
        }
    )
    .extend(uart.UART_DEVICE_SCHEMA)
    .extend(cv.COMPONENT_SCHEMA),
    cv.only_on(["esp32", "esp8266"]),
)

FINAL_VALIDATE_SCHEMA = uart.final_validate_device_schema(
    "iskra_am550", require_rx=True
)


async def to_code(config):
    var = cg.new_Pvariable(config[CONF_ID])
    await cg.register_component(var, config)
    await uart.register_uart_device(var, config)
    cg.add(var.set_receive_timeout(config[CONF_RECEIVE_TIMEOUT].total_milliseconds))
    if CONF_DECRYPTION_KEY in config:
        cg.add(var.set_decryption_key(config[CONF_DECRYPTION_KEY]))
    if CORE.is_esp32:
        esp32.add_idf_component(name="esphome/dlms_parser", ref=DLMS_PARSER_VERSION)
    else:
        cg.add_library("esphome/dlms_parser", DLMS_PARSER_VERSION)
