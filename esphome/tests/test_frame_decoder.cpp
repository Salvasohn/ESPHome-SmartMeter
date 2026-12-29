// End to end: encrypt a synthetic AM550 telegram with a made-up key, wrap it
// raw, as M-Bus and as HDLC, and decode it again.
#include <cassert>
#include <cstdio>
#include <vector>

#include <mbedtls/gcm.h>

#include <dlms_parser/decryption/aes_128_gcm_decryptor_mbedtls.h>

#include "frame_decoder.h"
#include "positional_layout.h"

using namespace esphome::dlms_positional;
using Bytes = std::vector<uint8_t>;

static const uint8_t KEY[16] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15};

static Bytes plain_telegram() {
  Bytes p = {0x02, 0x09, 0x09, 0x0c, 0x07, 0xe8, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x00, 0xff, 0xc4, 0x00};
  for (uint8_t i = 1; i <= 8; i++)
    p.insert(p.end(), {0x06, 0x00, 0x00, 0x00, i});
  return p;
}

// general-glo-ciphering, security control 0x20 (encryption only).
static Bytes encrypted_apdu(const Bytes &plain) {
  const uint8_t title[8] = {'T', 'E', 'S', 'T', 0, 0, 0, 1};
  const uint8_t counter[4] = {0, 0, 0, 7};
  uint8_t iv[12];
  std::copy(title, title + 8, iv);
  std::copy(counter, counter + 4, iv + 8);
  Bytes cipher(plain.size());
  uint8_t tag[16];
  mbedtls_gcm_context gcm;
  mbedtls_gcm_init(&gcm);
  assert(mbedtls_gcm_setkey(&gcm, MBEDTLS_CIPHER_ID_AES, KEY, 128) == 0);
  assert(mbedtls_gcm_crypt_and_tag(&gcm, MBEDTLS_GCM_ENCRYPT, plain.size(), iv, sizeof(iv), nullptr, 0, plain.data(),
                                   cipher.data(), sizeof(tag), tag) == 0);
  mbedtls_gcm_free(&gcm);
  Bytes apdu = {0xDB, 0x08};
  apdu.insert(apdu.end(), title, title + 8);
  apdu.push_back(static_cast<uint8_t>(cipher.size() + 5));
  apdu.push_back(0x20);
  apdu.insert(apdu.end(), counter, counter + 4);
  apdu.insert(apdu.end(), cipher.begin(), cipher.end());
  return apdu;
}

static Bytes mbus_frame(const Bytes &apdu) {
  const auto l = static_cast<uint8_t>(apdu.size() + 5);
  Bytes body = {0x53, 0xff, 0x00, 0x01, 0x67};
  body.insert(body.end(), apdu.begin(), apdu.end());
  uint8_t sum = 0;
  for (auto b : body)
    sum += b;
  Bytes frame = {0x68, l, l, 0x68};
  frame.insert(frame.end(), body.begin(), body.end());
  frame.insert(frame.end(), {sum, 0x16});
  return frame;
}

static uint16_t crc_x25(const uint8_t *data, size_t n) {
  uint16_t crc = 0xFFFF;
  for (size_t i = 0; i < n; i++) {
    crc ^= data[i];
    for (int b = 0; b < 8; b++)
      crc = (crc & 1) ? (crc >> 1) ^ 0x8408 : crc >> 1;
  }
  return crc ^ 0xFFFF;
}

static Bytes hdlc_frame(const Bytes &apdu) {
  Bytes llc_apdu = {0xE6, 0xE7, 0x00};
  llc_apdu.insert(llc_apdu.end(), apdu.begin(), apdu.end());
  // format(2) dst(1) src(1) ctrl(1) hcs(2) payload fcs(2)
  const size_t length = 9 + llc_apdu.size();
  Bytes inner = {static_cast<uint8_t>(0xA0 | (length >> 8)), static_cast<uint8_t>(length), 0x21, 0x23, 0x13};
  const auto hcs = crc_x25(inner.data(), inner.size());
  inner.insert(inner.end(), {static_cast<uint8_t>(hcs), static_cast<uint8_t>(hcs >> 8)});
  inner.insert(inner.end(), llc_apdu.begin(), llc_apdu.end());
  const auto fcs = crc_x25(inner.data(), inner.size());
  inner.insert(inner.end(), {static_cast<uint8_t>(fcs), static_cast<uint8_t>(fcs >> 8)});
  Bytes frame = {0x7E};
  frame.insert(frame.end(), inner.begin(), inner.end());
  frame.push_back(0x7E);
  return frame;
}

static bool decodes(Bytes frame, dlms_parser::Aes128GcmDecryptor *decryptor) {
  Element e[MAX_ELEMENTS];
  if (!parse_flat_structure(decode_frame(frame, decryptor), 9, e))
    return false;
  return e[1].number == 1 && e[8].number == 8;
}

int main() {
  const auto plain = plain_telegram();
  const auto apdu = encrypted_apdu(plain);
  dlms_parser::Aes128GcmDecryptorMbedTls decryptor;
  assert(!decodes(apdu, &decryptor));  // no key set
  decryptor.set_decryption_key(*dlms_parser::Aes128GcmDecryptionKey::from_bytes(KEY));

  assert(decodes(apdu, &decryptor));
  assert(decodes(mbus_frame(apdu), &decryptor));
  assert(decodes(hdlc_frame(apdu), &decryptor));
  assert(decodes(plain, &decryptor));

  auto truncated = hdlc_frame(apdu);
  truncated.resize(truncated.size() - 4);
  assert(!decodes(truncated, &decryptor));

  uint8_t wrong[16] = {};
  decryptor.set_decryption_key(*dlms_parser::Aes128GcmDecryptionKey::from_bytes(wrong));
  assert(!decodes(apdu, &decryptor));

  std::puts("frame_decoder: ok");
  return 0;
}
