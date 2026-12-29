# ESPHome SmartMeter

ESPHome firmware that reads an electricity meter through its optical (IR) customer interface and reports the readings to Home Assistant, without cloud or MQTT broker. It replaces a Tasmota reading head running the Smart Meter Interface.

| Entity | OBIS | Unit | Content |
| --- | --- | --- | --- |
| Energy import | 1-0:1.8.0 | kWh | meter register, energy taken from the grid |
| Energy export | 1-0:2.8.0 | kWh | meter register, energy fed into the grid |
| Power | 1-0:16.7.0 | W | current power |
| Meter number | 1-0:96.1.0 | hex | server ID of the meter (diagnostic) |
| Invalid values | — | count | dropped values and damaged telegrams since start (diagnostic) |
| Restart in safe mode | — | button | recovery and updates, see [below](#updating) |

Values are published at most every 10 s.

## Supported hardware

| Part | Used here |
| --- | --- |
| Reading head | [bitShake SmartMeterReader AIR](https://www.amazon.de/dp/B0CCMXSPVX) (ESP32-C3, IR receive on GPIO5) |
| Meter | **Itron 3.HZ** (type 3.HZ-BC-D4-A1-12, bidirectional), unencrypted binary **SML**, 9600 baud |

The readings are confirmed on one unit; the spike filter and error counter are tested on the host only. The Itron file is **not** for the Iskra AM550, which the Tasmota documentation lists as an encrypted DLMS meter.

## Other SML meters (untested)

[`esphome/meters/`](esphome/meters/) holds 48 more definitions, generated from the SML scripts in the [Tasmota documentation](https://tasmota.github.io/docs/Smart-Meter-Interface/). **None has been tried on a meter.** To use one, comment out the Itron line in your device YAML and enable the line of your meter; all are listed there.

They differ from the Itron file:

- no spike filter and no error counter;
- entity names are derived from the OBIS codes;
- the scaler of the telegram is applied, as Tasmota does, so compare the first readings with the meter's display.

## Modbus devices (untested)

The `modbus_*.yaml` files in [`esphome/meters/`](esphome/meters/) define 21 meters, inverters and controllers read over Modbus RTU, converted from the same documentation. **None has been tried on a device.**

The bitShake reading head cannot read them. You need an ESP32 with an RS485 transceiver:

| Substitution | Default | Meaning |
| --- | --- | --- |
| `rx_pin` | set in the device file | receive pin, adjust to your board |
| `tx_pin` | GPIO4 | transmit pin |

A transceiver without automatic direction control also needs `flow_control_pin` in the `modbus` section of the meter file. Only reading is implemented; check baud rate, parity and device address against your device.

## ASCII OBIS meters (untested)

The `obis_*.yaml` files define 23 meters that send their readings as text (IEC 62056-21). ESPHome has no decoder for this, so each file contains its own. **None has been tried on a meter.**

- Meters that send on their own only need `rx_pin`.
- Others are asked for their data every `poll_interval_ms` (60 s or more); this needs the IR transmitter on `tx_pin` (default GPIO4, the usual pin of the bitShake head, not verified). Some of them then change from 300 baud to a faster rate; the tests do not simulate that change.
- The checksum of the readout is not verified, and there is no spike filter.
- Meters on a P1 port (115200 baud) may need an inverted `rx_pin`.

Not covered: Modbus TCP (Fronius, SMA), the JANZ C3801 (its register widths do not follow Modbus), the Kamstrup Multical M401, and everything the documentation reads by other means (M-Bus, encrypted DLMS, Kamstrup binary, CAN, VBus, eBus, raw).

## Installation

You need ESPHome 2026.12 or newer, Home Assistant and, for the first installation, USB access to the reading head.

### 1. Secure the way back

On a Tasmota reader, save **Configuration → Backup Configuration** and the script, then read the whole flash:

```bash
python -m esptool --chip esp32c3 --port COM4 read-flash 0 ALL tasmota-backup.bin
```

Keep the file private; it contains your Wi-Fi credentials. Replace `COM4` with your port.

### 2. Create the device in ESPHome

1. Create a new device and replace its configuration with [`esphome/smartmeter_standalone.yaml`](esphome/smartmeter_standalone.yaml). The meter definition is downloaded from this repository, from the version tag in `firmware_version`.
2. Change `name` and `friendly_name` if you like.
3. Add the entries of [`esphome/secrets.example.yaml`](esphome/secrets.example.yaml) to your `secrets.yaml`. A key for `api_encryption_key` is generated on the [ESPHome API page](https://esphome.io/components/api/).

### 3. Flash over USB

In the ESPHome dashboard choose **Install → Manual download → Factory format** and write the file:

```bash
python -m esptool --chip esp32c3 --port COM4 write-flash 0x0 smartmeter-factory.bin
```

This also replaces Tasmota's partition table, so later updates work over Wi-Fi.

### 4. Add to Home Assistant

Home Assistant offers the new ESPHome device under **Settings → Devices & services**. Enter your `api_encryption_key`. Put the reading head on the meter and compare the first readings with the meter's display.

## Updating

Set `firmware_version` in your YAML to the new version and install over Wi-Fi. See the [changelog](CHANGELOG.md).

A unit that was converted through Tasmota's web update keeps Tasmota's partitions and logs `OTA updates are impossible`. Flash it once over USB as above, or see [hardware](hardware/README.md#converted-without-usb).

## Configuration

Set these under `substitutions` in your YAML.

| Substitution | Default | Meaning |
| --- | --- | --- |
| `rx_pin` | GPIO5 | IR receive pin |
| `report_interval` | 10s | shortest time between two published values |
| `max_power_kw` | 30 | highest power the connection can carry |
| `max_power_step_w` | 5000 | a larger power change between two telegrams must be seen twice |
| `confirm_count` | 10 | telegrams after which a rejected energy value that stays is accepted |

## Spike filter

Implausible values are dropped before they reach Home Assistant:

- an energy register that falls, or grows faster than `max_power_kw` allows;
- a power beyond `max_power_kw`;
- a power jump above `max_power_step_w` that the next telegram does not confirm.

**Invalid values** counts each of them, and each telegram with a checksum error. Every one is logged as a `spike_filter` warning with the reason, the value, the last accepted value, the difference, the time since then and the limit, as far as they apply.

After a start the energy sensors wait for three matching telegrams. A wrong value inside the plausible range cannot be recognised, and one that stays for `confirm_count` telegrams is taken over.

## Adding an SML meter

For a meter you can test, everything specific is in one file. The reference is [`esphome/meters/itron_3hz.yaml`](esphome/meters/itron_3hz.yaml): baud rate, OBIS codes, scaling and filter. Copy it, adapt it and select your file in the device configuration.

**Check the scaling.** ESPHome's `sml` sensor publishes the raw integer and ignores the scaler in the telegram, while Tasmota applies it. The factor `0.0001` fits a meter that counts in 0.1 Wh. If readings are off by a power of ten, this factor is the cause; a meter whose precision setting changes also changes it.

## Troubleshooting

| Symptom | Cause |
| --- | --- |
| All entities "unavailable" | Home Assistant is not connected to the device; check its ESPHome log |
| Entities "unknown" | no telegram arrives: check the position of the reading head |
| Readings off by a factor of ten | scaling, see above |
| `OTA updates are impossible` | Tasmota's partitions, see [Updating](#updating) |

To see the raw bytes, add this to your YAML. The output contains your meter number.

```yaml
uart:
  debug:
    direction: RX
    after:
      timeout: 100ms
    sequence:
      - lambda: UARTDebug::log_hex(direction, bytes, ' ');
```

An SML telegram starts with `1B 1B 1B 1B 01 01 01 01`.

## Development

| Path | Content |
| --- | --- |
| [`esphome/meters/`](esphome/meters/) | one ESPHome package per meter |
| [`esphome/smartmeter.yaml`](esphome/smartmeter.yaml) | device configuration using the local files (CI) |
| [`esphome/smartmeter_standalone.yaml`](esphome/smartmeter_standalone.yaml) | device configuration for the ESPHome dashboard |
| [`esphome/tests/`](esphome/tests/) | tests with made-up telegrams on ESPHome's host platform |
| [`hardware/`](hardware/README.md) | reading head and meter interface |

Build, with a `secrets.yaml` next to the configuration:

```bash
esphome compile esphome/smartmeter.yaml
```

Test (Linux):

```bash
python3 esphome/tests/test_spike_filter.py
python3 esphome/tests/test_sml_meters.py      # all untested SML meters, about 10 minutes
python3 esphome/tests/test_modbus_meters.py   # all Modbus packages
python3 esphome/tests/test_obis_meters.py     # all ASCII OBIS packages
```

Repository rules: [AGENTS.md](AGENTS.md).

## Support the project

If this project saved you some time, you can [sponsor it on GitHub](https://github.com/sponsors/Salvasohn). Sponsoring is voluntary and does not include support or a promise of new features.

## License

Code and documentation: [MIT](LICENSE). Third-party material: [NOTICE](NOTICE.md).
