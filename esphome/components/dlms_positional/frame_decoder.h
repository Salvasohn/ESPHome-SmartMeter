// Transport (HDLC, M-Bus or raw), decryption and APDU unwrapping by dlms_parser.
// No ESPHome dependencies, so it is tested on the host.
#pragma once

#include <cstdint>
#include <span>

#include <dlms_parser/apdu_handler.h>
#include <dlms_parser/hdlc_decoder.h>
#include <dlms_parser/mbus_decoder.h>

namespace esphome::dlms_positional {

// Decodes in place and returns the AXDR payload; empty on error.
inline std::span<uint8_t> decode_frame(std::span<uint8_t> frame, dlms_parser::Aes128GcmDecryptor *decryptor) {
  if (frame.empty())
    return {};
  if (frame[0] == 0x7E) {
    frame = dlms_parser::decode_hdlc_frames_in_place(frame);
  } else if (frame[0] == 0x68) {
    frame = dlms_parser::decode_mbus_frames_in_place(frame);
  }
  if (frame.empty())
    return {};
  return dlms_parser::parse_apdu_in_place(frame, decryptor);
}

}  // namespace esphome::dlms_positional
