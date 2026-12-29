# Changelog

## 00.00.03 — 2026-12-29

- **The owner's meter sends unencrypted SML**, as its running Tasmota script shows. Replace the encrypted DLMS decoder with ESPHome's `sml` component: energy import and export, power, meter number.
- Remove the component `iskra_am550` and its host tests; no own code is left. No decryption key is needed.
- Build only, not verified on hardware.

## 00.00.02 — 2026-12-29

- Target the owner's reader, the bitShake SmartMeterReader AIR (ESP32-C3, IR receive on GPIO5).
- All Iskra AM550 decoding is in one library file, `iskra_am550_decoder.h`; the component `dlms_positional` became `iskra_am550` with named sensors.
- Only the Iskra AM550 is implemented. Synthetic tests and build only.

## 00.00.01 — 2026-12-29

- Project rules, agents, CI and version tagging.
- Iskra AM550 (Wiener Netze) with the new component `dlms_positional` for DLMS telegrams without OBIS codes.
- Synthetic host tests and ESPHome build. Not verified on hardware.
