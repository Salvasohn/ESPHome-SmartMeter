#!/usr/bin/env python3
"""Run the Modbus packages on ESPHome's host platform against a simulated device.

The expected values come from the Tasmota lines in each package's header
(register, data type, divisor), read here independently of the YAML. This
checks the conversion, not any real device.

Usage: test_modbus_meters.py [modbus_*.yaml ...]   (default: all)
"""
import os
import pty
import queue
import re
import select
import struct
import subprocess
import sys
import tempfile
import threading
import time
import tty
from pathlib import Path

from test_spike_filter import ESPHOME


def crc16(data):
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return bytes([crc & 0xFF, crc >> 8])


def encode(mask, number):
    """Registers holding a test value in the byte order of a Tasmota mask, and that value."""
    if mask in ("ffffffff", "FFffFFff"):
        value = number + 0.5
        data = struct.pack(">f", value)
    else:
        value = -number if mask.startswith("S") else number
        width = 4 if len(mask) >= 8 else 2
        data = value.to_bytes(width, "big", signed=value < 0)
    words = [data[i : i + 2] for i in range(0, len(data), 2)]
    if mask.endswith("sss") or mask.endswith("uus") or mask == "FFffFFff":
        words.reverse()
    return words, value


def expectations(meter):
    """Return the register bank and the expected value of every header line."""
    head = re.search(r"^#   \+1,.*$", meter, flags=re.M)[0][4:]
    requests = [r.strip().lstrip("rR") for r in head.split(",")[8:] if r.strip()]
    bank, expected, keys = {}, [], {}
    for line in re.findall(r"^#   (1,[0-9a-fA-F]{6}.*)$", meter, flags=re.M):
        match = re.match(r"1,[0-9a-fA-F]{6}((?:x\d+|x{2})*)([A-Za-z]+?)(?:x{2}|x\d+)*@i(\d+):([\d.]+),", line)
        if not match or match[2] not in ("UUuu", "SSss", "UUuuUUuu", "SSssSSss", "UUuuUUuus", "SSssSSsss",
                                         "ffffffff", "FFffFFff"):
            continue
        skip = sum(int(t[1:]) if t[1:] != "x" else 1 for t in re.findall(r"x\d+|xx", match[1]))
        request = requests[int(match[3])]
        slave, function = int(request[:2], 16), int(request[2:4], 16)
        address = int(request[4:8], 16) + skip // 2
        key = (slave, function, address)
        if key not in keys:
            words, value = encode(match[2], 100 + len(keys))
            keys[key] = value
            for offset, word in enumerate(words):
                bank[(slave, function, address + offset)] = word
        expected.append(keys[key] / float(match[4]))
    return bank, expected


def serve(master, bank, stop):
    buffer = b""
    while not stop.is_set():
        if not select.select([master], [], [], 0.02)[0]:
            continue
        buffer += os.read(master, 256)
        while len(buffer) >= 8:
            frame = buffer[:8]
            if crc16(frame[:6]) != frame[6:] or frame[1] not in (3, 4):
                buffer = buffer[1:]
                continue
            buffer = buffer[8:]
            slave, function, start, count = struct.unpack(">BBHH", frame[:6])
            data = b"".join(bank.get((slave, function, start + i), b"\x00\x00") for i in range(count))
            reply = bytes([slave, function, len(data)]) + data
            os.write(master, reply + crc16(reply))


def run(path, tmp):
    meter = path.read_text()
    bank, expected = expectations(meter)
    idents = re.findall(r"^  - platform: modbus_controller\n    modbus_controller_id: \w+\n    id: (\w+)$",
                        meter, flags=re.M)
    if len(idents) != len(expected):
        return f"{len(idents)} sensors for {len(expected)} lines"
    for ident in idents:
        line = f"    id: {ident}\n"
        report = f'    on_value:\n      - logger.log: {{format: "PUBLISHED {ident} %s", args: [to_string(x).c_str()]}}\n'
        meter = meter.replace(line, line + report, 1)

    master, slave = pty.openpty()
    tty.setraw(slave)
    port = Path(f"/tmp/smartmeter-mb-{os.getpid()}")
    port.symlink_to(os.ttyname(slave))
    pins = "  rx_pin: ${rx_pin}\n  tx_pin: ${tx_pin}\n"
    assert pins in meter
    meter = meter.replace(pins, f"  port: {port}\n").replace("substitutions:\n  tx_pin: GPIO4\n", "")
    config = Path(tmp) / "meter.yaml"
    config.write_text(
        'substitutions:\n  report_interval: "2s"\nesphome:\n  name: modbustest\nhost:\nlogger:\n  level: DEBUG\n' + meter
    )
    process, stop = None, threading.Event()
    got = {}
    try:
        build = subprocess.run(
            ["esphome", "compile", str(config)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
        )
        if build.returncode:
            return "build failed\n" + build.stdout[-3000:]
        program = next(Path(tmp).rglob("program"))
        threading.Thread(target=serve, args=(master, bank, stop), daemon=True).start()
        process = subprocess.Popen([str(program)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        lines = queue.Queue()
        threading.Thread(target=lambda: [lines.put(x) for x in process.stdout], daemon=True).start()
        end = time.time() + 30
        while time.time() < end and len(got) < len(idents):
            try:
                line = lines.get(timeout=0.1)
            except queue.Empty:
                continue
            if match := re.search(r"PUBLISHED (\w+) (-?[\d.]+)", line):
                got[match[1]] = float(match[2])
    finally:
        stop.set()
        if process:
            process.terminate()
            process.wait()
        time.sleep(0.1)
        port.unlink()
        os.close(master)
        os.close(slave)
    return "; ".join(
        f"{ident}: {got.get(ident)} != {value}"
        for ident, value in zip(idents, expected)
        if ident not in got or abs(got[ident] - value) > max(abs(value) * 1e-5, 2e-4)
    )


def main():
    paths = [Path(a).resolve() for a in sys.argv[1:]] or sorted((ESPHOME / "meters").glob("modbus_*.yaml"))
    failed = 0
    with tempfile.TemporaryDirectory() as tmp:
        for path in paths:
            error = run(path, tmp)
            failed += bool(error)
            print(("FAIL " if error else "ok   ") + path.name + (f": {error}" if error else ""), flush=True)
    print(f"{len(paths) - failed}/{len(paths)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
