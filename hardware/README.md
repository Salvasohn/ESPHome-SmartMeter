# Hardware

The reader board of this project is not identified yet. The defaults assume an ESP8266 (`d1_mini`) with the meter on **GPIO3** (UART0 RX), as in the Tasmota "Iskra AM550" script (`+1,3,r,0,9600,...`).

Before flashing, note from the running Tasmota device:

- chip and board (console command `Status 2` and the web UI "Information" page),
- the meter line `+1,<pin>,...` of the script and any `=so2` option (signal inversion),
- a settings backup (**Configuration → Backup Configuration**) and a copy of the script. Keep them private; the script contains your decryption key.

If the signal needs inversion in software, replace `rx_pin: ${rx_pin}` in the meter file by a pin block with `inverted: true`.

## Meter interface (Iskra AM550, Wiener Netze)

9600 8N1, AES-128-GCM encrypted push. Wiring and whether the interface has to be enabled: see the grid operator's [customer interface description](https://www.wienernetze.at/kundenschnittstelle2). Not verified in this project.

## First installation from Tasmota

Upload the factory image over USB serial, or over Tasmota's **Firmware Upgrade** page if the board allows it. Neither path has been tried in this project. Serial flashing with a full backup is the recoverable one.
