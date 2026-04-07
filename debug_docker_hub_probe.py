#!/usr/bin/env python3
"""Probe réseau hôte vers Docker Hub (auth.docker.io). Logs NDJSON pour debug session."""
# region agent log
import json
import socket
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen

_LOG = Path(__file__).resolve().parent / "debug-53929d.log"
_SESSION = "53929d"


def _log(hypothesis_id: str, location: str, message: str, data: dict) -> None:
    line = json.dumps(
        {
            "sessionId": _SESSION,
            "hypothesisId": hypothesis_id,
            "location": location,
            "message": message,
            "data": data,
            "timestamp": int(time.time() * 1000),
            "runId": "docker-hub-probe",
        },
        ensure_ascii=False,
    )
    _LOG.parent.mkdir(parents=True, exist_ok=True)
    with _LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


# endregion agent log


def main() -> int:
    host = "auth.docker.io"
    port = 443

    # H2 — DNS
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        addrs = list({x[4][0] for x in infos})
        _log("H2", "dns", "getaddrinfo ok", {"host": host, "addresses": addrs[:8]})
    except OSError as e:
        _log("H2", "dns", "getaddrinfo failed", {"host": host, "error": str(e)})
        addrs = []

    # H1 — TCP connect (same family as Docker often uses first A record)
    if addrs:
        for ip in addrs[:4]:
            t0 = time.perf_counter()
            try:
                s = socket.create_connection((ip, port), timeout=15)
                dt_ms = int((time.perf_counter() - t0) * 1000)
                s.close()
                _log(
                    "H1",
                    "tcp",
                    "tcp connect ok",
                    {"ip": ip, "port": port, "elapsed_ms": dt_ms},
                )
            except OSError as e:
                dt_ms = int((time.perf_counter() - t0) * 1000)
                _log(
                    "H1",
                    "tcp",
                    "tcp connect failed",
                    {"ip": ip, "port": port, "elapsed_ms": dt_ms, "error": str(e)},
                )

    # H4 — HTTPS / TLS (minimal HEAD)
    url = f"https://{host}/"
    t0 = time.perf_counter()
    try:
        req = Request(url, method="HEAD")
        with urlopen(req, timeout=20) as r:
            _log(
                "H4",
                "https",
                "HEAD ok",
                {
                    "url": url,
                    "status": getattr(r, "status", None),
                    "elapsed_ms": int((time.perf_counter() - t0) * 1000),
                },
            )
    except Exception as e:  # noqa: BLE001
        _log(
            "H4",
            "https",
            "HEAD failed",
            {
                "url": url,
                "elapsed_ms": int((time.perf_counter() - t0) * 1000),
                "error": type(e).__name__ + ": " + str(e),
            },
        )

    # H1b — token endpoint (proche du flux Docker)
    token_url = "https://auth.docker.io/token?service=registry.docker.io&scope=repository:library/debian:pull"
    t0 = time.perf_counter()
    try:
        with urlopen(token_url, timeout=25) as r:
            body_len = len(r.read(500))
            _log(
                "H1",
                "token",
                "token GET ok",
                {
                    "elapsed_ms": int((time.perf_counter() - t0) * 1000),
                    "read_bytes": body_len,
                },
            )
    except Exception as e:  # noqa: BLE001
        _log(
            "H1",
            "token",
            "token GET failed",
            {
                "elapsed_ms": int((time.perf_counter() - t0) * 1000),
                "error": type(e).__name__ + ": " + str(e),
            },
        )

    print(f"Probe terminée. Voir {_LOG}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
