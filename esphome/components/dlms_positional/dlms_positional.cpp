#include "dlms_positional.h"

#include <cstring>

#include "esphome/core/application.h"
#include "esphome/core/log.h"
#include "frame_decoder.h"
#include "positional_layout.h"

namespace esphome::dlms_positional {

static const char *const TAG = "dlms_positional";

void DlmsPositional::set_decryption_key(const char *hex) {
  const auto key = dlms_parser::Aes128GcmDecryptionKey::from_hex(hex);
  if (key.has_value())
    this->decryptor_.set_decryption_key(*key);
}

void DlmsPositional::setup() {
  uint8_t byte;
  while (this->available() && this->read_byte(&byte)) {
  }
}

void DlmsPositional::dump_config() {
  ESP_LOGCONFIG(TAG, "DLMS positional:\n  Elements: %u\n  Receive timeout: %u ms\n  Decryption key: %s",
                this->elements_, static_cast<unsigned>(this->receive_timeout_ms_),
                this->decryptor_.decryption_key().has_value() ? "set" : "not set");
}

// A telegram ends when the line has been idle for receive_timeout.
void DlmsPositional::loop() {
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

void DlmsPositional::process_frame_() {
  ESP_LOGV(TAG, "Telegram of %u bytes", static_cast<unsigned>(this->length_));
  const auto payload = decode_frame({this->buffer_.data(), this->length_}, &this->decryptor_);
  Element elements[MAX_ELEMENTS];
  if (!parse_flat_structure(payload, this->elements_, elements)) {
    ESP_LOGW(TAG, "Telegram of %u bytes not decoded: check decryption key, wiring and layout",
             static_cast<unsigned>(this->length_));
    return;
  }
#ifdef USE_SENSOR
  for (const auto &item : this->sensors_) {
    if (item.index < this->elements_ && elements[item.index].kind == Element::Kind::NUMBER)
      item.sensor->publish_state(static_cast<float>(elements[item.index].number));
  }
#endif
#ifdef USE_TEXT_SENSOR
  for (const auto &item : this->text_sensors_) {
    if (item.index >= this->elements_ || elements[item.index].kind != Element::Kind::BYTES)
      continue;
    const auto bytes = elements[item.index].bytes;
    char date_time[32];
    if (format_date_time(bytes, date_time)) {
      item.sensor->publish_state(date_time);
    } else {
      item.sensor->publish_state(reinterpret_cast<const char *>(bytes.data()), bytes.size());
    }
  }
#endif
}

}  // namespace esphome::dlms_positional
