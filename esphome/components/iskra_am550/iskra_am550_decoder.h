// Iskra AM550 (Wiener Netze) decoding library. Everything that depends on the
// meter is in this file; adapt it here if your telegram differs.
//
// Line: 9600 8N1. Transport: HDLC, M-Bus or raw, AES-128-GCM encrypted.
// Payload: a structure of 9 values without OBIS codes:
//   02 09 | 09 0C <date-time> | 8 x (06 <uint32>)
//
// No ESPHome or hardware dependencies, so it is tested on the host.
#pragma once

#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <span>

#include <dlms_parser/apdu_handler.h>
#include <dlms_parser/hdlc_decoder.h>
#include <dlms_parser/mbus_decoder.h>

namespace esphome::iskra_am550 {

// Values in telegram order, after the date-time. The names match the sensor keys.
enum Value : uint8_t {
  ENERGY_IMPORT,
  ENERGY_EXPORT,
  REACTIVE_ENERGY_IMPORT,
  REACTIVE_ENERGY_EXPORT,
  POWER_IMPORT,
  POWER_EXPORT,
  REACTIVE_POWER_IMPORT,
  REACTIVE_POWER_EXPORT,
  VALUE_COUNT,
};

// Raw unit to published unit: Wh -> kWh, varh -> kvarh, W and var unchanged.
static constexpr double DIVISOR[VALUE_COUNT] = {1000, 1000, 1000, 1000, 1, 1, 1, 1};

struct Reading {
  char time[32];  // "YYYY-MM-DD HH:MM:SS", meter local time
  double values[VALUE_COUNT];
};

// Decrypted payload to values. Anything but the exact layout (wrong key,
// truncated telegram, other meter) returns false and leaves `out` unspecified.
inline bool parse_payload(std::span<const uint8_t> data, Reading &out) {
  static constexpr size_t HEADER = 2 + 2 + 12;           // structure, date-time
  static constexpr size_t SIZE = HEADER + VALUE_COUNT * 5;  // tag + uint32
  if (data.size() != SIZE || data[0] != 0x02 || data[1] != VALUE_COUNT + 1 || data[2] != 0x09 || data[3] != 12)
    return false;

  const uint8_t *t = data.data() + 4;
  const unsigned year = (t[0] << 8) | t[1];
  if (year < 2000 || year > 2099 || t[2] < 1 || t[2] > 12 || t[3] < 1 || t[3] > 31 || t[5] > 23 || t[6] > 59 ||
      t[7] > 59)
    return false;
  snprintf(out.time, sizeof(out.time), "%04u-%02u-%02u %02u:%02u:%02u", year, unsigned{t[2]}, unsigned{t[3]},
           unsigned{t[5]}, unsigned{t[6]}, unsigned{t[7]});

  for (size_t i = 0; i < VALUE_COUNT; i++) {
    const uint8_t *v = data.data() + HEADER + i * 5;
    if (v[0] != 0x06)
      return false;
    const uint32_t raw = (uint32_t{v[1]} << 24) | (uint32_t{v[2]} << 16) | (uint32_t{v[3]} << 8) | v[4];
    out.values[i] = raw / DIVISOR[i];
  }
  return true;
}

// Full telegram as received on the UART. Modifies `frame` while decrypting.
inline bool decode_telegram(std::span<uint8_t> frame, dlms_parser::Aes128GcmDecryptor *decryptor, Reading &out) {
  if (frame.empty())
    return false;
  if (frame[0] == 0x7E) {
    frame = dlms_parser::decode_hdlc_frames_in_place(frame);
  } else if (frame[0] == 0x68) {
    frame = dlms_parser::decode_mbus_frames_in_place(frame);
  }
  if (frame.empty())
    return false;
  return parse_payload(dlms_parser::parse_apdu_in_place(frame, decryptor), out);
}

}  // namespace esphome::iskra_am550
