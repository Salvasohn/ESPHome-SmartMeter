# Changelog

## 00.00.13 — 2026-12-29

- Add 23 untested ASCII OBIS (IEC 62056-21) definitions from the Tasmota documentation. Tested on ESPHome's host platform against a simulated meter.

## 00.00.12 — 2026-12-29

- Add 21 untested Modbus RTU definitions from the Tasmota documentation. Tested on ESPHome's host platform against a simulated device.

## 00.00.11 — 2026-12-29

- Add 48 untested definitions for SML meters from the Tasmota documentation, listed as comments in the device configurations. Built and run on ESPHome's host platform with made-up telegrams; none tried on a meter.
- No change for the Itron 3.HZ.

## 00.00.10 — 2026-12-29

- Add the sponsor button and a note in the README. No code changes.

## 00.00.09 — 2026-12-29

- Name the meter correctly: it is an Itron 3.HZ, not an Iskra AM550. The meter file is now `esphome/meters/itron_3hz.yaml`; readings and filter are unchanged.
- **Action needed:** change `files:` in your device YAML to `esphome/meters/itron_3hz.yaml`.

## 00.00.08 — 2026-12-29

- Rewrite the documentation. No change to the firmware.
- The default branch is `master`; the workflows follow it.
- The repository is public: the standalone configuration needs no GitHub token.
- At the owner's request, commits 00.00.01 to 00.00.07 were rewritten to the owner's name and their tags moved. The contents are unchanged.

## 00.00.07 — 2026-12-29

- Add the diagnostic sensor "Invalid values" and a detailed log warning for every dropped value or damaged telegram. Tested on the host platform.

## 00.00.06 — 2026-12-29

- Add a spike filter for energy and power, tested on ESPHome's host platform with made-up telegrams. Not yet observed on hardware.
- Owner confirms the readings of 00.00.05.

## 00.00.05 — 2026-12-29

- Fix: energy import and export were 10 times too high (seen on hardware). ESPHome's `sml` does not apply the telegram's scaler; the factor to kWh is now 0.0001.

## 00.00.04 — 2026-12-29

- Fix: send the meter number as hex. As binary text it made Home Assistant drop the connection in a loop, so no value arrived (seen on hardware with 00.00.03).
- Add the button "Restart in safe mode" and document updating a unit converted from Tasmota over the air.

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
