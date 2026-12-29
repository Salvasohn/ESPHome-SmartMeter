# Changelog

## 00.00.02 — 2026-12-29

- Target the owner's reader, the bitShake SmartMeterReader AIR (ESP32-C3, IR receive on GPIO5).
- All Iskra AM550 decoding is in one library file, `iskra_am550_decoder.h`; the component `dlms_positional` became `iskra_am550` with named sensors.
- Only the Iskra AM550 is implemented. Synthetic tests and build only.

## 00.00.01 — 2026-12-29

- Project rules, agents, CI and version tagging.
- Iskra AM550 (Wiener Netze) with the new component `dlms_positional` for DLMS telegrams without OBIS codes.
- Synthetic host tests and ESPHome build. Not verified on hardware.
