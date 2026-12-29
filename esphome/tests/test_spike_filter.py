#!/usr/bin/env python3
"""Run the meter package on ESPHome's host platform and feed it SML telegrams.

Needs `esphome` on the PATH, a C++ compiler and Linux (pseudo terminals).
"""
import os
import pty
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
import tty
from pathlib import Path

ESPHOME = Path(__file__).resolve().parent.parent
BASE = 12345.0  # made-up register, kWh


def crc_x25(data):
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ 0x8408 if crc & 1 else crc >> 1
    return crc ^ 0xFFFF


def octets(value):
    return bytes([len(value) + 1]) + value


def unsigned(value, size):
    return bytes([0x60 | (size + 1)]) + value.to_bytes(size, "big")


def signed(value, size):
    return bytes([0x50 | (size + 1)]) + value.to_bytes(size, "big", signed=True)


def sml_list(*items):
    return bytes([0x70 | len(items)]) + b"".join(items)


def entry(obis, unit, scaler, value):
    skip = b"\x01"
    return sml_list(octets(bytes(obis)), skip, skip, unsigned(unit, 1), signed(scaler, 1), value, skip)


def telegram(energy_kwh, power_w):
    values = sml_list(
        entry((1, 0, 1, 8, 0, 255), 30, -1, unsigned(round(energy_kwh * 10000), 8)),
        entry((1, 0, 16, 7, 0, 255), 27, 0, signed(power_w, 4)),
    )
    skip = b"\x01"
    response = sml_list(skip, octets(b"\x0a\x01TST"), skip, skip, values, skip, skip)
    message = sml_list(
        octets(b"\x01"), unsigned(0, 1), unsigned(0, 1),
        sml_list(unsigned(0x0701, 2), response), unsigned(0, 2), b"\x00",
    )
    body = b"\x1b\x1b\x1b\x1b\x01\x01\x01\x01" + message
    fill = -len(body) % 4
    body += bytes(fill) + b"\x1b\x1b\x1b\x1b\x1a" + bytes([fill])
    crc = crc_x25(body)
    return body + bytes([crc & 0xFF, crc >> 8])


def config(port):
    meter = (ESPHOME / "meters" / "iskra_am550.yaml").read_text()
    assert "  rx_pin: ${rx_pin}\n" in meter
    meter = meter.replace("  rx_pin: ${rx_pin}\n", f"  port: {port}\n")
    meter = meter.replace("substitutions:\n", 'substitutions:\n  report_interval: "0s"\n')
    # Sensor states are not logged at this level: report what passes the filters.
    for name in ("Energy import", "Power"):
        line = f'    name: "{name}"\n'
        assert line in meter
        report = f'    on_value:\n      - logger.log: {{format: "PUBLISHED {name} = %.4f", args: [x]}}\n'
        meter = meter.replace(line, line + report)
    return "esphome:\n  name: filtertest\nhost:\nlogger:\n  level: DEBUG\n" + meter


def main():
    master, slave = pty.openpty()
    tty.setraw(slave)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "filtertest.yaml"
        # ESPHome accepts only a port path with two components, not /dev/pts/N.
        port = Path(f"/tmp/smartmeter-test-{os.getpid()}")
        port.symlink_to(os.ttyname(slave))
        path.write_text(config(port))
        build = subprocess.run(
            ["esphome", "compile", str(path)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
        )
        if build.returncode:
            sys.exit(build.stdout[-4000:])
        program = next(Path(tmp).rglob("program"))
        process = subprocess.Popen([str(program)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        lines = queue.Queue()
        threading.Thread(target=lambda: [lines.put(line) for line in process.stdout], daemon=True).start()
        time.sleep(1)

        def send(energy, power, count=1):
            """Feed telegrams and return the published (energy, power) values."""
            published = {"Energy import": [], "Power": []}
            for _ in range(count):
                os.write(master, telegram(energy, power))
                end = time.time() + 0.15
                while time.time() < end:
                    try:
                        line = lines.get(timeout=0.02)
                    except queue.Empty:
                        continue
                    match = re.search(r"PUBLISHED (Energy import|Power) = (-?\d+\.\d+)", line)
                    if match:
                        published[match[1]].append(float(match[2]))
            return published["Energy import"], published["Power"]

        def near(values, expected):
            return len(values) == len(expected) and all(abs(a - b) < 0.002 for a, b in zip(values, expected))

        def check(name, result, energy, power):
            ok = near(result[0], energy) and near(result[1], power)
            print(("ok   " if ok else "FAIL ") + name + ("" if ok else f": {result}"))
            return ok

        try:
            results = [
                # Energy needs three matching telegrams after a start.
                check("start", send(BASE, 500, 3), [BASE], [500, 500, 500]),
                check("normal", send(BASE + 0.001, 600), [BASE + 0.001], [600]),
                check("energy spike up", send(BASE * 10, 600), [], [600]),
                check("energy spike down", send(12.0, 600), [], [600]),
                check("after spikes", send(BASE + 0.002, 600), [BASE + 0.002], [600]),
                check("real power step", send(BASE + 0.002, 8000, 2), [BASE + 0.002] * 2, [8000]),
                check("single power spike", send(BASE + 0.002, 25000), [BASE + 0.002], []),
                check("after power spike", send(BASE + 0.002, 8000), [BASE + 0.002], [8000]),
                check("impossible power", send(BASE + 0.002, 900000, 3), [BASE + 0.002] * 3, []),
                check("persistent new value: not yet", send(BASE + 100, 8000, 9), [], [8000] * 9),
                check("persistent new value: accepted", send(BASE + 100, 8000), [BASE + 100], [8000]),
            ]
        finally:
            process.terminate()
            process.wait()
            port.unlink()
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
