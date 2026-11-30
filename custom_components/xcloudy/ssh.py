"""Run start/stop commands on the cloudflared host via the system ssh client."""

from __future__ import annotations

import asyncio
import os
from typing import Any

from homeassistant.core import HomeAssistant

KNOWN_HOSTS = ("ssh", "xcloudy_known_hosts")


class SshError(Exception):
    """SSH command failed."""


async def run_ssh(hass: HomeAssistant, control: dict[str, Any], command: str, timeout: float = 30) -> str:
    known_hosts = hass.config.path(".storage", *KNOWN_HOSTS)
    await hass.async_add_executor_job(lambda: os.makedirs(os.path.dirname(known_hosts), mode=0o700, exist_ok=True))
    args = [
        "ssh",
        "-i", control["key_file"],
        "-p", str(control.get("port", 22)),
        "-o", "BatchMode=yes",
        "-o", "ConnectTimeout=10",
        "-o", "StrictHostKeyChecking=accept-new",   # trust on first use, then pinned
        "-o", f"UserKnownHostsFile={known_hosts}",
        f"{control['username']}@{control['host']}",
        command,
    ]
    try:
        proc = await asyncio.create_subprocess_exec(
            *args, stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
    except FileNotFoundError as err:
        raise SshError("ssh client not found") from err
    try:
        out, err = await asyncio.wait_for(proc.communicate(), timeout)
    except TimeoutError as exc:
        proc.kill()
        await proc.wait()
        raise SshError(f"timeout after {int(timeout)} s") from exc
    if proc.returncode:
        lines = [ln for ln in err.decode(errors="replace").strip().splitlines() if not ln.startswith("Warning: Permanently added")]
        raise SshError(lines[-1] if lines else f"exit code {proc.returncode}")
    return out.decode(errors="replace")
