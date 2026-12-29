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

## First installation from Tasmota

Not tried in this project. Before changing anything:

- save the Tasmota settings (**Configuration → Backup Configuration**) and the script,;
- read the whole flash over USB with `esptool read-flash` if the board is reachable that way: it is the way back to Tasmota.

Then write the ESPHome factory image over USB. Do not upload it through Tasmota's web update: Tasmota uses a different partition layout.
