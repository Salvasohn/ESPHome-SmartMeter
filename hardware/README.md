# Hardware

## Reader: bitShake SmartMeterReader AIR

Infrared reading head with ESP32-C3-MINI-1 and Tasmota preinstalled ([Amazon](https://www.amazon.de/dp/B0CCMXSPVX)).

| Signal | Pin |
| --- | --- |
| IR receive | GPIO5 |
| IR transmit (not used: the meter pushes by itself) | GPIO4 |

The pins come from community guides, not from a manufacturer document, and are not verified on this unit. Compare them with the line `+1,<pin>,...` of the script on the running Tasmota device.

## Meter interface (Iskra AM550, Wiener Netze)

9600 8N1, AES-128-GCM encrypted push. Enable the customer interface and get the key in the grid operator's [smart meter portal](https://www.wienernetze.at/kundenschnittstelle2).

## First installation from Tasmota

Not tried in this project. Before changing anything:

- save the Tasmota settings (**Configuration → Backup Configuration**) and the script, and keep them private (the script contains your key);
- read the whole flash over USB with `esptool read-flash` if the board is reachable that way: it is the way back to Tasmota.

Then write the ESPHome factory image over USB. Do not upload it through Tasmota's web update: Tasmota uses a different partition layout.
