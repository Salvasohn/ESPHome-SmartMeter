// Pure decoder for a flat AXDR structure of scalar values. No ESPHome or hardware
// dependencies, so it is tested on the host.
#pragma once

#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <span>

namespace esphome::dlms_positional {

static constexpr size_t MAX_ELEMENTS = 32;

struct Element {
  enum class Kind : uint8_t { NONE, NUMBER, BYTES };
  Kind kind{Kind::NONE};
  double number{0};
  std::span<const uint8_t> bytes{};
};

// Accepts only "structure of exactly `count` scalars" that fills `data` completely.
// Anything else (wrong key, truncated frame, other layout) returns false.
inline bool parse_flat_structure(std::span<const uint8_t> data, size_t count, Element (&out)[MAX_ELEMENTS]) {
  if (count == 0 || count > MAX_ELEMENTS || data.size() < 2 || data[0] != 0x02 || data[1] != count)
    return false;
  size_t pos = 2;
  for (size_t i = 0; i < count; i++) {
    if (pos >= data.size())
      return false;
    const uint8_t type = data[pos++];
    size_t size = 0;
    bool is_signed = false;
    bool is_bytes = false;
    switch (type) {
      case 0x00: break;                                  // null
      case 0x03: case 0x11: case 0x16: size = 1; break;  // boolean, uint8, enum
      case 0x0F: size = 1; is_signed = true; break;      // int8
      case 0x10: size = 2; is_signed = true; break;      // int16
      case 0x12: size = 2; break;                        // uint16
      case 0x05: size = 4; is_signed = true; break;      // int32
      case 0x06: size = 4; break;                        // uint32
      case 0x14: size = 8; is_signed = true; break;      // int64
      case 0x15: size = 8; break;                        // uint64
      case 0x19: size = 12; is_bytes = true; break;      // date-time
      case 0x09: case 0x0A:                              // octet string, visible string
        if (pos >= data.size() || data[pos] > 0x7F)
          return false;
        size = data[pos++];
        is_bytes = true;
        break;
      default: return false;
    }
    if (size > data.size() - pos)
      return false;
    Element element;
    if (is_bytes) {
      element.kind = Element::Kind::BYTES;
      element.bytes = data.subspan(pos, size);
    } else if (type != 0x00) {
      uint64_t raw = 0;
      for (size_t b = 0; b < size; b++)
        raw = (raw << 8) | data[pos + b];
      if (is_signed && size < 8 && (raw & (uint64_t{1} << (size * 8 - 1))))
        raw |= ~uint64_t{0} << (size * 8);
      element.kind = Element::Kind::NUMBER;
      element.number = is_signed ? static_cast<double>(static_cast<int64_t>(raw)) : static_cast<double>(raw);
    }
    out[i] = element;
    pos += size;
  }
  return pos == data.size();
}

// "YYYY-MM-DD HH:MM:SS" from a 12-byte COSEM date-time. False if implausible.
inline bool format_date_time(std::span<const uint8_t> v, char (&out)[32]) {
  if (v.size() != 12)
    return false;
  const unsigned year = (v[0] << 8) | v[1];
  if (year < 2000 || year > 2099 || v[2] < 1 || v[2] > 12 || v[3] < 1 || v[3] > 31 || v[5] > 23 || v[6] > 59 ||
      v[7] > 59)
    return false;
  snprintf(out, sizeof(out), "%04u-%02u-%02u %02u:%02u:%02u", year, static_cast<unsigned>(v[2]),
           static_cast<unsigned>(v[3]), static_cast<unsigned>(v[5]), static_cast<unsigned>(v[6]),
           static_cast<unsigned>(v[7]));
  return true;
}

}  // namespace esphome::dlms_positional
