# ESPHome SmartMeter

ESPHome firmware that reads an electricity meter through its customer interface and reports the readings to Home Assistant. It replaces a Tasmota reader with the Smart Meter Interface.

## Meters

| Meter | File | Status |
| --- | --- | --- |
| Iskra AM550 (Wiener Netze) | [`esphome/meters/iskra_am550.yaml`](esphome/meters/iskra_am550.yaml) | synthetic tests and ESP32-C3 build; **not verified on hardware** |

Only this meter is implemented. All meter specific decoding (transport, value order, scaling) is in one library file, [`iskra_am550_decoder.h`](esphome/components/iskra_am550/iskra_am550_decoder.h): adapt it there if your telegram differs.

Reader: [bitShake SmartMeterReader AIR](https://www.amazon.de/dp/B0CCMXSPVX), see [hardware](hardware/README.md).

## Setup

1. Back up your Tasmota settings and script; they are the way back. See [hardware](hardware/README.md).
2. Get the 32 character decryption key of your meter from the grid operator's web portal.
3. In the ESPHome dashboard create a device and replace its configuration with [`esphome/smartmeter_standalone.yaml`](esphome/smartmeter_standalone.yaml). It is preset for the bitShake reader.
4. Add the entries of [`esphome/secrets.example.yaml`](esphome/secrets.example.yaml) to your `secrets.yaml`, including a read-only GitHub token while this repository is private. The version tag must exist.
5. Install. The first installation from Tasmota is described in [hardware](hardware/README.md).

## Entities of the Iskra AM550

Meter time, energy import and export (kWh), reactive energy (kvarh), power import and export (W), reactive power (var). Values have the precision of a 32-bit float: above about 16 MWh the registers are rounded to a few Wh.

If nothing arrives, the log shows either nothing (reading head position, meter interface not enabled) or `Telegram ... not decoded` (wrong key or a different layout).

## Development

```bash
esphome/tests/run.sh
```

```bash
esphome compile esphome/smartmeter.yaml
```

Repository rules: [AGENTS.md](AGENTS.md). Changes: [CHANGELOG](CHANGELOG.md). Third-party material: [NOTICE](NOTICE.md). License: [MIT](LICENSE).
