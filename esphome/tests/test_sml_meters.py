#!/usr/bin/env python3
"""Run the untested meter packages on ESPHome's host platform with made-up telegrams.

Every OBIS code of a package is sent with scaler -1; the published values must
match the package's own divisor. This checks the code, not any real meter.

Usage: test_sml_meters.py [meter.yaml ...]   (default: all but itron_3hz)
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

from test_spike_filter import ESPHOME, octets, signed, sml_list, unsigned, crc_x25

RAW = 1234560  # made-up register


def telegram(codes):
    skip = b"\x01"
    entries = []
    for code in codes:
        obis = bytes(int(x) for x in re.split(r"[-:.]", code)) + b"\xff"
        value = octets(b"\x0a\x01TST") if code.endswith((":96.1.0", ":0.0.9")) else signed(RAW, 4)
        entries.append(sml_list(octets(obis), skip, skip, unsigned(30, 1), signed(-1, 1), value, skip))
    assert len(entries) < 16
    values = sml_list(*entries)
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


def run(path, tmp):
    meter = path.read_text()
    expected = {}
    for code, ident, divisor in re.findall(
        r'if \(code == "([^"]+)"\)\n\s*id\((\w+)\)\.publish_state\(value(?: / ([\d.e+]+))?\);', meter
    ):
        expected[ident] = (code, RAW / 10 / float(divisor or 1))
    texts = re.findall(r'if \(code == "([^"]+)"\) \{\n\s*id\((\w+)\)', meter)
    for ident in [*expected, *(i for _, i in texts)]:
        line = f"    id: {ident}\n"
        assert line in meter, (path.name, ident)
        report = f'    on_value:\n      - logger.log: {{format: "PUBLISHED {ident} %s", args: ['
        report += 'x.c_str()]}\n' if ident not in expected else 'to_string(x).c_str()]}\n'
        meter = meter.replace(line, line + report)

    master, slave = pty.openpty()
    tty.setraw(slave)
    port = Path(f"/tmp/smartmeter-lib-{os.getpid()}")
    port.symlink_to(os.ttyname(slave))
    assert "  rx_pin: ${rx_pin}\n" in meter
    meter = meter.replace("  rx_pin: ${rx_pin}\n", f"  port: {port}\n")
    config = Path(tmp) / "meter.yaml"
    config.write_text(
        'substitutions:\n  report_interval: "0s"\nesphome:\n  name: metertest\nhost:\nlogger:\n  level: DEBUG\n' + meter
    )
    process = None
    try:
        build = subprocess.run(
            ["esphome", "compile", str(config)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
        )
        if build.returncode:
            return "build failed\n" + build.stdout[-3000:]
        program = next(Path(tmp).rglob("program"))
        process = subprocess.Popen([str(program)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        lines = queue.Queue()
        threading.Thread(target=lambda: [lines.put(x) for x in process.stdout], daemon=True).start()
        time.sleep(1)
        codes = [c for c, _ in expected.values()] + [c for c, _ in texts]
        # A telegram list holds at most 15 entries in this encoder.
        for start in range(0, len(codes), 15):
            os.write(master, telegram(codes[start : start + 15]))
            time.sleep(0.3)
        got = {}
        while not lines.empty():
            if match := re.search(r"PUBLISHED (\w+) ([0-9a-f.\-]+)", lines.get()):
                got[match[1]] = match[2]
    finally:
        if process:
            process.terminate()
            process.wait()
        port.unlink()
        os.close(master)
        os.close(slave)
    wrong = [
        f"{ident}: {got.get(ident)} != {value}"
        for ident, (_, value) in expected.items()
        if ident not in got or abs(float(got[ident]) - value) > max(abs(value) * 1e-6, 1e-4)
    ]
    wrong += [f"{ident}: {got.get(ident)}" for _, ident in texts if got.get(ident) != "0a01545354"]
    return "; ".join(wrong)


def main():
    paths = [Path(a).resolve() for a in sys.argv[1:]] or sorted(
        p for p in (ESPHOME / "meters").glob("*.yaml") if p.name != "itron_3hz.yaml" and not p.name.startswith(("modbus_", "obis_"))
    )
    failed = 0
    # One build directory, so only the generated code is rebuilt for each meter.
    with tempfile.TemporaryDirectory() as tmp:
        for path in paths:
            error = run(path, tmp)
            failed += bool(error)
            print(("FAIL " if error else "ok   ") + path.name + (f": {error}" if error else ""), flush=True)
    print(f"{len(paths) - failed}/{len(paths)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
