# ESPHome SmartMeter

ESPHome firmware that reads an electricity meter through its customer interface and reports the readings to Home Assistant. It replaces a Tasmota reader with the Smart Meter Interface.

## Meter

One meter is implemented: the owner's "Iskra AM550", read as **unencrypted SML** like the Tasmota script that runs on the device. Everything meter specific (baud rate, OBIS codes, scaling, names) is in one file, [`esphome/meters/iskra_am550.yaml`](esphome/meters/iskra_am550.yaml). ESPHome's `sml` component decodes it; there is no own code.

Status: runs on the owner's reader and receives the meter's SML (seen with 00.00.03). Energy was 10 times too high with 00.00.04; the corrected scaling of 00.00.05 is **not yet verified** against the meter.

Reader: [bitShake SmartMeterReader AIR](https://www.amazon.de/dp/B0CCMXSPVX), see [hardware](hardware/README.md).

## Setup

1. Back up your Tasmota settings and script; they are the way back.
2. In the ESPHome dashboard create a device and replace its configuration with [`esphome/smartmeter_standalone.yaml`](esphome/smartmeter_standalone.yaml).
3. Add the entries of [`esphome/secrets.example.yaml`](esphome/secrets.example.yaml) to your `secrets.yaml`, including a read-only GitHub token while this repository is private.
4. Install. The first installation from Tasmota is described in [hardware](hardware/README.md).

## Entities

| Entity | OBIS | Unit |
| --- | --- | --- |
| Energy import | 1-0:1.8.0 | kWh |
| Energy export | 1-0:2.8.0 | kWh |
| Power | 1-0:16.7.0 | W |
| Meter number | 1-0:96.1.0 | text |

Values are published at most every `report_interval` (10 s). If nothing arrives, check the position of the reading head.

## Development

```bash
esphome compile esphome/smartmeter.yaml
```

Repository rules: [AGENTS.md](AGENTS.md). Changes: [CHANGELOG](CHANGELOG.md). Third-party material: [NOTICE](NOTICE.md). License: [MIT](LICENSE).
