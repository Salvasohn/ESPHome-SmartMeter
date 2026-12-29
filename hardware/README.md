# Hardware

## Reading head: bitShake SmartMeterReader AIR

Infrared reading head with an ESP32-C3-MINI-1 and Tasmota preinstalled ([Amazon](https://www.amazon.de/dp/B0CCMXSPVX)).

| Signal | Pin | Evidence |
| --- | --- | --- |
| IR receive | GPIO5 | working on the owner's unit |
| IR transmit (not used) | GPIO4 | community guides; `User` in the Tasmota template |
| Button (not used) | GPIO9 | Tasmota template |

The owner's unit came with Tasmota 13.0.0 and the template `{"NAME":"ESP32","GPIO":[0,0,0,0,1,0,0,0,0,32,0,0,0,0,0,0,0,0,0,0,0,0],"FLAG":0,"BASE":1}`.

## Meter interface

9600 baud 8N1, binary SML, not encrypted, sent by the meter without a request. The Tasmota script that read it, as the reference for the ESPHome definition:

```
+1,5,s,16,9600,Power
1,77070100600100ff@#,Zählernummer,,Meter_Number,0
1,77070100010800ff@1000,Verbrauch,kWh,Total_in,4
1,77070100100700ff@1,Leistung,W,Power_curr,0
1,77070100020800ff@1000,Erzeugung,kWh,Total_out,4
```

## Converted without USB

Installing the ESPHome image through Tasmota's web update works, but the unit keeps Tasmota's partitions. ESPHome then logs `OTA updates are impossible` and cannot update itself. From ESPHome's source, not tried here:

1. Restart into Tasmota's safeboot: press **Restart in safe mode** in Home Assistant, or interrupt power 10 times in a row, each time within 60 s after it started.
2. In the safeboot web page, upload the **OTA format** image built by ESPHome under **Firmware Upgrade**.

The owner converted the unit for good over USB instead.
