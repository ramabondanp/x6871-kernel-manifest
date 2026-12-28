# SPDX-License-Identifier: GPL-2.0-only
"""Run one QEMU guest. Save its RAM over QMP when it panics or hangs."""
import json
import os
import signal
import socket
import subprocess
import time


class Monitor:
    def __init__(self, path, deadline, vm):
        self.deadline = deadline
        self.sock = socket.socket(socket.AF_UNIX)
        while True:
            try:
                self.sock.connect(path)
                break
            except (FileNotFoundError, ConnectionRefusedError):
                if vm.poll() is not None:
                    self.sock.close()
                    raise ValueError("QEMU berhenti sebelum QMP siap") from None
                if time.monotonic() > deadline:
                    raise TimeoutError from None
                time.sleep(0.05)
        self.buffer = b""

    def message(self):
        """Return the next JSON line, or None when QEMU closes the socket."""
        while b"\n" not in self.buffer:
            left = self.deadline - time.monotonic()
            if left <= 0:
                raise TimeoutError
            self.sock.settimeout(left)
            data = self.sock.recv(65536)
            if not data:
                return None
            self.buffer += data
        line, self.buffer = self.buffer.split(b"\n", 1)
        return json.loads(line)

    def command(self, name, **arguments):
        request = dict(execute=name, **({"arguments": arguments} if arguments else {}))
        self.sock.sendall(json.dumps(request).encode() + b"\n")
        while (reply := self.message()) is not None:
            if "error" in reply:
                raise ValueError(f"QMP {name}: {reply['error']['desc']}")
            if "return" in reply:
                return
        raise ValueError(f"QMP {name}: QEMU berhenti")

    def reset(self):
        """True after a guest reset (panic=-1), False after power-off or exit."""
        while (event := self.message()) is not None:
            if event.get("event") == "SHUTDOWN":
                return event["data"]["reason"] == "guest-reset"
        return False


def run_vm(command, log, timeout, tmp, dump=None):
    """Return QEMU's exit code (None on timeout) and whether RAM was saved."""
    if dump is None:
        try:
            return subprocess.run(command, stdin=subprocess.DEVNULL, stdout=log,
                                  stderr=subprocess.STDOUT, timeout=timeout).returncode, False
        except subprocess.TimeoutExpired:
            return None, False
    # A path relative to the directory descriptor avoids the 108-byte socket limit.
    directory = os.open(tmp, os.O_DIRECTORY)
    vm = subprocess.Popen([*command, "-action", "shutdown=pause",
                           "-qmp", "unix:qmp,server=on,wait=on"], cwd=tmp,
                          stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
    monitor = None
    try:
        hung = False
        try:
            monitor = Monitor(f"/proc/self/fd/{directory}/qmp", time.monotonic() + timeout, vm)
            monitor.message()
            monitor.command("qmp_capabilities")
            save = monitor.reset()
        except TimeoutError:
            save = hung = True
        if save:
            monitor.deadline = time.monotonic() + 120
            monitor.command("stop")
            monitor.command("dump-guest-memory", paging=False, protocol=f"file:{dump}")
            # Untouched RAM is zero. Turn it into holes, 2 GiB becomes about 200 MiB.
            subprocess.run(["fallocate", "--dig-holes", dump], check=True)
        if vm.poll() is None:
            monitor.deadline = time.monotonic() + 30
            monitor.command("quit")
        code = vm.wait(30)
        return (None if hung else code), save
    finally:
        if monitor:
            monitor.sock.close()
        if vm.poll() is None:
            vm.send_signal(signal.SIGKILL)
            vm.wait()
        os.close(directory)
        (tmp / "qmp").unlink(missing_ok=True)
