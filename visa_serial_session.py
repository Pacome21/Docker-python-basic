#!/usr/bin/env python3
"""
Ouvre ou ferme (cycle court) une ressource VISA série via PyVISA-proxy.

Le conteneur n’embarque pas NI-VISA : définir PYVISA_PROXY (hôte:port du serveur
proxy sur Windows) et passer la ressource telle qu’elle apparaît côté Windows,
ex. ASRL1::INSTR — pas de chaîne visa:// vers NI-VISA Server depuis Linux.
"""

from __future__ import annotations

import argparse
import os
import signal
import sys
import time

import pyvisa
from pyvisa.errors import VisaIOError
from pyvisa.resources import Resource


def build_resource_manager() -> pyvisa.ResourceManager:
    """
    Backend PyVISA :
    - PYVISA_PROXY=hôte:port → ResourceManager("hôte:port@proxy") ;
    - PYVISA_LIBRARY → chemin ou alias explicite ;
    - sinon @py (instruments locaux au conteneur ou TCPIP::…::SOCKET, etc.).
    """
    proxy = os.environ.get("PYVISA_PROXY", "").strip()
    if proxy:
        backend = proxy if proxy.endswith("@proxy") else f"{proxy}@proxy"
        return pyvisa.ResourceManager(backend)

    lib = os.environ.get("PYVISA_LIBRARY", "").strip()
    if lib:
        return pyvisa.ResourceManager(lib)

    return pyvisa.ResourceManager("@py")


def cmd_open(resource: str, timeout_ms: int) -> int:
    """Ouvre la ressource et la garde jusqu'à SIGINT/SIGTERM, puis ferme proprement."""
    rm = build_resource_manager()
    inst: Resource | None = None
    stop = False

    def handle(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, handle)
    signal.signal(signal.SIGTERM, handle)

    try:
        inst = rm.open_resource(resource, open_timeout=timeout_ms)
        if hasattr(inst, "timeout"):
            inst.timeout = timeout_ms
        print(f"Session ouverte: {resource}", file=sys.stderr)
        proxy_hint = os.environ.get("PYVISA_PROXY", "").strip()
        if proxy_hint:
            print(f"  (backend PyVISA-proxy: {proxy_hint})", file=sys.stderr)
        print("Envoyez SIGINT (Ctrl+C) ou SIGTERM pour fermer.", file=sys.stderr)
        while not stop:
            time.sleep(0.2)
        return 0
    except VisaIOError as e:
        print(f"Erreur VISA: {e}", file=sys.stderr)
        if not os.environ.get("PYVISA_PROXY", "").strip():
            print(
                "Note: sans PYVISA_PROXY, le backend @py ne voit pas le COM Windows. "
                "Voir README (PyVISA-proxy sur l’hôte).",
                file=sys.stderr,
            )
        return 1
    finally:
        if inst is not None:
            try:
                inst.close()
                print("Session fermée.", file=sys.stderr)
            except VisaIOError as e:
                print(f"Avertissement à la fermeture: {e}", file=sys.stderr)


def cmd_close(resource: str, timeout_ms: int) -> int:
    """Cycle court: ouverture puis fermeture immédiate (test de connectivité / libération)."""
    rm = build_resource_manager()
    inst: Resource | None = None
    try:
        inst = rm.open_resource(resource, open_timeout=timeout_ms)
        if hasattr(inst, "timeout"):
            inst.timeout = timeout_ms
        print(f"Ouverture OK: {resource}", file=sys.stderr)
        return 0
    except VisaIOError as e:
        print(f"Erreur VISA: {e}", file=sys.stderr)
        if not os.environ.get("PYVISA_PROXY", "").strip():
            print(
                "Note: sans PYVISA_PROXY, le backend @py ne voit pas le COM Windows.",
                file=sys.stderr,
            )
        return 1
    finally:
        if inst is not None:
            try:
                inst.close()
                print("Session fermée (close).", file=sys.stderr)
            except VisaIOError as e:
                print(f"Avertissement à la fermeture: {e}", file=sys.stderr)


def default_timeout_ms() -> int:
    raw = os.environ.get("VISA_TIMEOUT_MS", "10000").strip()
    try:
        return max(1, int(raw))
    except ValueError:
        return 10000


def resolve_resource(args: argparse.Namespace) -> str | None:
    if getattr(args, "resource", None):
        return str(args.resource).strip() or None
    r = os.environ.get("VISA_RESOURCE", "").strip()
    return r or None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Ouvre ou ferme (cycle court) un port série via PyVISA-proxy depuis Docker. "
            "Ressource typique côté Windows : ASRL1::INSTR (pas visa:// depuis le conteneur)."
        )
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=None,
        metavar="MS",
        help="Timeout VISA en ms (défaut: 10000 ou variable VISA_TIMEOUT_MS)",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    p_open = sub.add_parser("open", help="Ouvre la session jusqu'à interruption")
    p_open.add_argument(
        "resource",
        nargs="?",
        help="Ressource VISA côté proxy (sinon variable d'environnement VISA_RESOURCE)",
    )

    p_close = sub.add_parser(
        "close",
        help="Ouvre puis ferme tout de suite (test connectivité / libération)",
    )
    p_close.add_argument(
        "resource",
        nargs="?",
        help="Ressource VISA (sinon VISA_RESOURCE)",
    )

    args = parser.parse_args(argv)
    timeout_ms = args.timeout if args.timeout is not None else default_timeout_ms()
    resource = resolve_resource(args)
    if not resource:
        print(
            "Erreur: ressource manquante. "
            "Fournissez-la en argument ou via la variable d'environnement VISA_RESOURCE.",
            file=sys.stderr,
        )
        return 2

    if args.command == "open":
        return cmd_open(resource, timeout_ms)
    if args.command == "close":
        return cmd_close(resource, timeout_ms)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
