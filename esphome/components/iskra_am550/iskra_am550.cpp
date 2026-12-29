#include "iskra_am550.h"

#include "esphome/core/application.h"
#include "esphome/core/log.h"

namespace esphome::iskra_am550 {

static const char *const TAG = "iskra_am550";

void IskraAm550::set_decryption_key(const char *hex) {
  const auto key = dlms_parser::Aes128GcmDecryptionKey::from_hex(hex);
  if (key.has_value())
    this->decryptor_.set_decryption_key(*key);
}

void IskraAm550::setup() {
  uint8_t byte;
  while (this->available() && this->read_byte(&byte)) {
  }
}

void IskraAm550::dump_config() {
  ESP_LOGCONFIG(TAG, "Iskra AM550:\n  Receive timeout: %u ms\n  Decryption key: %s",
                static_cast<unsigned>(this->receive_timeout_ms_),
                this->decryptor_.decryption_key().has_value() ? "set" : "not set");
}

// A telegram ends when the line has been idle for receive_timeout.
void IskraAm550::loop() {
  uint8_t byte;
  while (this->available() && this->read_byte(&byte)) {
    if (this->length_ < this->buffer_.size()) {
      this->buffer_[this->length_++] = byte;
    } else {
      this->overflow_ = true;
    }
    this->last_byte_ms_ = App.get_loop_component_start_time();
  }
  if (this->length_ == 0 || App.get_loop_component_start_time() - this->last_byte_ms_ <= this->receive_timeout_ms_)
    return;
  if (this->overflow_) {
    ESP_LOGW(TAG, "Telegram larger than %u bytes dropped", static_cast<unsigned>(this->buffer_.size()));
  } else {
    this->process_frame_();
  }
  this->length_ = 0;
  this->overflow_ = false;
}

void IskraAm550::process_frame_() {
  ESP_LOGV(TAG, "Telegram of %u bytes", static_cast<unsigned>(this->length_));
  Reading reading;
  if (!decode_telegram({this->buffer_.data(), this->length_}, &this->decryptor_, reading)) {
    ESP_LOGW(TAG, "Telegram of %u bytes not decoded: check decryption key and reading head position",
             static_cast<unsigned>(this->length_));
    return;
  }
#ifdef USE_SENSOR
  for (size_t i = 0; i < VALUE_COUNT; i++) {
    if (this->sensors_[i] != nullptr)
      this->sensors_[i]->publish_state(static_cast<float>(reading.values[i]));
  }
#endif
#ifdef USE_TEXT_SENSOR
  if (this->time_sensor_ != nullptr)
    this->time_sensor_->publish_state(reading.time);
#endif
}

}  // namespace esphome::iskra_am550
