# Hardware

## Reader: bitShake SmartMeterReader AIR

Infrared reading head with ESP32-C3-MINI-1 and Tasmota preinstalled ([Amazon](https://www.amazon.de/dp/B0CCMXSPVX)).

| Signal | Pin | Evidence |
| --- | --- | --- |
| IR receive | GPIO5 | meter line `+1,5,s,16,9600` of the running script |
| IR transmit (not used) | GPIO4 | community guides; set to `User` in the Tasmota template |
| Button | GPIO9 | Tasmota template (not used by this firmware) |

The unit runs Tasmota 13.0.0 with the template `{"NAME":"ESP32","GPIO":[0,0,0,0,1,0,0,0,0,32,0,0,0,0,0,0,0,0,0,0,0,0],"FLAG":0,"BASE":1}` (base ESP32-C3).

## Meter interface

9600 baud, binary SML, not encrypted, sent by the meter without a request.

## Installation from Tasmota

Before changing anything, save the Tasmota settings (**Configuration → Backup Configuration**) and the script, and read the whole flash over USB with `esptool read-flash` if possible: it is the way back to Tasmota.

**Over USB (recommended):** write the ESPHome factory image. It brings ESPHome's partition table, so later updates go over Wi-Fi as usual.

**Over Tasmota's web update:** the unit keeps Tasmota's partitions. ESPHome then logs `OTA updates are impossible` and cannot update itself. To update:

1. Restart into Tasmota's safeboot: press **Restart in safe mode** in Home Assistant, or interrupt power 10 times in a row, each time within 60 s after it started.
2. In the safeboot web page, upload the **OTA format** image built by ESPHome under **Firmware Upgrade**.

Observed on the owner's unit: the installation from Tasmota runs and logs the warning above. The safeboot update path follows from ESPHome's source and is not yet tried.
