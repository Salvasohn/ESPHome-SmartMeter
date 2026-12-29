#include <cassert>
#include <cstdio>
#include <cstring>
#include <vector>

#include "positional_layout.h"

using namespace esphome::dlms_positional;

int main() {
  // Decrypted example telegram from the Tasmota "Iskra AM550" notes.
  const std::vector<uint8_t> am550 = {
      0x02, 0x09, 0x09, 0x0c, 0x07, 0xe8, 0x0b, 0x0e, 0x04, 0x12, 0x0c, 0x0c, 0x00, 0xff, 0xc4, 0x00,
      0x06, 0x00, 0x01, 0x5a, 0xb1, 0x06, 0x00, 0x03, 0xdb, 0xc9, 0x06, 0x00, 0x00, 0x3d, 0x1b, 0x06,
      0x00, 0x02, 0x7b, 0xe4, 0x06, 0x00, 0x00, 0x00, 0x11, 0x06, 0x00, 0x00, 0x00, 0x00, 0x06, 0x00,
      0x00, 0x00, 0x00, 0x06, 0x00, 0x00, 0x00, 0xba};
  Element e[MAX_ELEMENTS];
  assert(parse_flat_structure(am550, 9, e));
  const double expected[] = {88753, 252873, 15643, 162788, 17, 0, 0, 186};
  for (int i = 0; i < 8; i++) {
    assert(e[i + 1].kind == Element::Kind::NUMBER);
    assert(e[i + 1].number == expected[i]);
  }
  char text[32];
  assert(e[0].kind == Element::Kind::BYTES && format_date_time(e[0].bytes, text));
  assert(std::strcmp(text, "2024-11-14 18:12:12") == 0);

  // Failure paths: wrong count, every truncation, trailing byte, unknown type, nesting.
  assert(!parse_flat_structure(am550, 8, e));
  for (size_t n = 0; n < am550.size(); n++)
    assert(!parse_flat_structure(std::span(am550).first(n), 9, e));
  auto longer = am550;
  longer.push_back(0);
  assert(!parse_flat_structure(longer, 9, e));
  assert(!parse_flat_structure(std::vector<uint8_t>{0x02, 0x01, 0x7f, 0x00}, 1, e));
  assert(!parse_flat_structure(std::vector<uint8_t>{0x02, 0x01, 0x02, 0x00}, 1, e));
  assert(!parse_flat_structure(am550, 0, e));

  // Signed values.
  assert(parse_flat_structure(std::vector<uint8_t>{0x02, 0x02, 0x10, 0xff, 0xfe, 0x05, 0xff, 0xff, 0xff, 0xff}, 2, e));
  assert(e[0].number == -2 && e[1].number == -1);

  std::puts("positional_layout: ok");
  return 0;
}
