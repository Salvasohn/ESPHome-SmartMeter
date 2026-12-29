#!/usr/bin/env bash
# Host tests. Needs g++ (C++20), git and the Mbed TLS headers (libmbedtls-dev).
set -Eeuo pipefail
cd "$(dirname "$0")/.."
out="$(mktemp -d)"
trap 'rm -rf "$out"' EXIT
component=components/dlms_positional
# Keep in step with DLMS_PARSER_VERSION in the component.
git clone -q -c advice.detachedHead=false --depth 1 --branch v2.2.2 \
  https://github.com/esphome-libs/dlms_parser "$out/dlms_parser"
src="$out/dlms_parser/src"
g++ -std=c++20 -Wall -Wextra -Werror -I"$component" tests/test_positional_layout.cpp -o "$out/layout"
"$out/layout"
g++ -std=c++20 -Wall -Wextra -I"$component" -I"$src" tests/test_frame_decoder.cpp \
  "$src"/dlms_parser/{apdu_handler,hdlc_decoder,mbus_decoder,utils}.cpp -lmbedcrypto -o "$out/decoder"
"$out/decoder"
