#!/usr/bin/env python3
"""Run the ASCII OBIS packages on ESPHome's host platform against a simulated meter.

The simulated meter waits for the request and the acknowledge of the script (if
it has any), then sends lines built from the Tasmota script in the package
header, with 7E1 parity bits. This checks the package, not any real meter; baud
rate changes are not simulated.

Usage: test_obis_meters.py [obis_*.yaml ...]   (default: all)
"""
import os
import pty
import queue
import re
import select
import subprocess
import sys
import tempfile
import threading
import time
import tty
from pathlib import Path

from test_spike_filter import ESPHOME


def with_parity(text):
    return bytes(c | (bin(c).count("1") & 1) << 7 for c in text.encode())


def script(meter):
    """Request, acknowledge, readout and the expected values from the header."""
    head = re.search(r"^#   \+\d,.*$", meter, flags=re.M)[0][4:]
    commands = re.findall(r'^#   sml\(1 1 "(\w+)"\)$', meter, flags=re.M)
    if not commands:
        commands = [f for f in head.split(",")[6:] if re.fullmatch(r"(2F|06)[0-9A-F]+", f)]
    commands = [bytes.fromhex("063030300D0A" if c == "060000D0A" else c) for c in commands]
    readout, expected = "", []
    for number, line in enumerate(re.findall(r"^#   (1,[^=].*)$", meter, flags=re.M)):
        match = re.match(r"1,([^@]+?)\(@([#\d.]+)\)?,", line)
        pattern, scale = match[1], match[2]
        code = pattern if ":" in pattern else ("1-0:1" + pattern if pattern.startswith(".") else "1-0:" + pattern)
        if pattern == "0":
            code = "0"
        if "*" not in code and number % 2:
            code += "*255"
        if scale == "#":
            readout += f"{code}(ID{number}X)\r\n"
            expected.append(f"ID{number}X")
        else:
            value = 100 + number + 0.5
            readout += f"{code}({value:010.3f}*unit)\r\n"
            expected.append(value / float(scale))
    return commands, "\x02" + readout + "!\r\n", expected


def serve(master, commands, readout, stop, seen):
    received, step, last = b"", 0, 0.0
    while not stop.is_set():
        if select.select([master], [], [], 0.02)[0]:
            received += bytes(c & 0x7F for c in os.read(master, 256))
        if step < len(commands):
            if commands[step] in received:
                seen.append(commands[step])
                received = b""
                step += 1
                if step == 1 and len(commands) > 1:
                    os.write(master, with_parity("/TST5made-up\r\n"))
                else:
                    last = 0.0
        if step == len(commands) and time.time() - last > 1:
            os.write(master, with_parity(readout))
            last = time.time()


def run(path, tmp):
    meter = path.read_text()
    commands, readout, expected = script(meter)
    idents = re.findall(r"^  - platform: template\n    id: (\w+)$", meter, flags=re.M)
    targets = re.findall(r"id\((\w+)\)\.publish_state", meter)
    if len(idents) != len(expected) or len(targets) != len(expected):
        return f"{len(idents)} entities for {len(expected)} lines"
    for ident, value in zip(targets, expected):
        line = f"    id: {ident}\n"
        argument = "x.c_str()" if isinstance(value, str) else "to_string(x).c_str()"
        report = f'    on_value:\n      - logger.log: {{format: "PUBLISHED {ident} %s", args: ["{argument}"]}}\n'
        meter = meter.replace(line, line + report.replace(f'["{argument}"]', f"['{argument}']"), 1)

    master, slave = pty.openpty()
    tty.setraw(slave)
    port = Path(f"/tmp/smartmeter-obis-{os.getpid()}")
    port.symlink_to(os.ttyname(slave))
    meter = meter.replace("  rx_pin: ${rx_pin}\n", f"  port: {port}\n")
    meter = meter.replace("  tx_pin: ${tx_pin}\n", "")
    meter = meter.replace("substitutions:\n  tx_pin: GPIO4\n", "substitutions:\n")
    meter = re.sub(r'  poll_interval_ms: "\d+"', '  poll_interval_ms: "20000"', meter)
    if "substitutions:\n" not in meter:
        meter = "substitutions:\n" + meter
    meter = meter.replace("substitutions:\n", 'substitutions:\n  report_interval: "0s"\n', 1)
    config = Path(tmp) / "meter.yaml"
    config.write_text("esphome:\n  name: obistest\nhost:\nlogger:\n  level: DEBUG\n" + meter)
    process, stop, seen, got = None, threading.Event(), [], {}
    try:
        build = subprocess.run(
            ["esphome", "compile", str(config)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
        )
        if build.returncode:
            return "build failed\n" + build.stdout[-3000:]
        program = next(Path(tmp).rglob("program"))
        threading.Thread(target=serve, args=(master, commands, readout, stop, seen), daemon=True).start()
        process = subprocess.Popen([str(program)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        lines = queue.Queue()
        threading.Thread(target=lambda: [lines.put(x) for x in process.stdout], daemon=True).start()
        end = time.time() + 10
        while time.time() < end and len(got) < len(targets):
            try:
                line = lines.get(timeout=0.1)
            except queue.Empty:
                continue
            if match := re.search(r"PUBLISHED (\w+) ([\w.\-]+)", line):
                got[match[1]] = match[2]
    finally:
        stop.set()
        if process:
            process.terminate()
            process.wait()
        time.sleep(0.1)
        port.unlink()
        os.close(master)
        os.close(slave)
    wrong = [] if seen == commands else [f"sent {seen} instead of {commands}"]
    for ident, value in zip(targets, expected):
        result = got.get(ident)
        if isinstance(value, str):
            if result != value:
                wrong.append(f"{ident}: {result} != {value}")
        elif result is None or abs(float(result) - value) > max(abs(value) * 1e-5, 2e-4):
            wrong.append(f"{ident}: {result} != {value}")
    return "; ".join(wrong)


def main():
    paths = [Path(a).resolve() for a in sys.argv[1:]] or sorted((ESPHOME / "meters").glob("obis_*.yaml"))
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
