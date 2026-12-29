#pragma once

#include <array>
#include <vector>

#include "esphome/core/component.h"
#include "esphome/core/defines.h"
#include "esphome/components/uart/uart.h"
#ifdef USE_SENSOR
#include "esphome/components/sensor/sensor.h"
#endif
#ifdef USE_TEXT_SENSOR
#include "esphome/components/text_sensor/text_sensor.h"
#endif

#ifdef USE_ESP8266
#include <dlms_parser/decryption/aes_128_gcm_decryptor_bearssl.h>
#elif __has_include(<psa/crypto.h>)
#include <dlms_parser/decryption/aes_128_gcm_decryptor_tfpsa.h>
#else
#include <dlms_parser/decryption/aes_128_gcm_decryptor_mbedtls.h>
#endif

namespace esphome::dlms_positional {

#ifdef USE_ESP8266
using Decryptor = dlms_parser::Aes128GcmDecryptorBearSsl;
#elif __has_include(<psa/crypto.h>)
using Decryptor = dlms_parser::Aes128GcmDecryptorTfPsa;
#else
using Decryptor = dlms_parser::Aes128GcmDecryptorMbedTls;
#endif

class DlmsPositional final : public Component, public uart::UARTDevice {
 public:
  void setup() override;
  void loop() override;
  void dump_config() override;

  void set_elements(uint8_t elements) { this->elements_ = elements; }
  void set_receive_timeout(uint32_t ms) { this->receive_timeout_ms_ = ms; }
  void set_decryption_key(const char *hex);
#ifdef USE_SENSOR
  void add_sensor(uint8_t index, sensor::Sensor *sensor) { this->sensors_.push_back({index, sensor}); }
#endif
#ifdef USE_TEXT_SENSOR
  void add_text_sensor(uint8_t index, text_sensor::TextSensor *sensor) {
    this->text_sensors_.push_back({index, sensor});
  }
#endif

 protected:
  void process_frame_();

  std::array<uint8_t, 1024> buffer_{};
  size_t length_{0};
  bool overflow_{false};
  uint32_t last_byte_ms_{0};
  uint32_t receive_timeout_ms_{1000};
  uint8_t elements_{0};
  Decryptor decryptor_;
#ifdef USE_SENSOR
  struct SensorItem {
    uint8_t index;
    sensor::Sensor *sensor;
  };
  std::vector<SensorItem> sensors_;
#endif
#ifdef USE_TEXT_SENSOR
  struct TextItem {
    uint8_t index;
    text_sensor::TextSensor *sensor;
  };
  std::vector<TextItem> text_sensors_;
#endif
};

}  // namespace esphome::dlms_positional
