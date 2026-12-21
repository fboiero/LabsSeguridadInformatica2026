#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Fernando Boiero — CyberLab UTN FRVM
"""
timeline.py — Ampliación del Lab 11. Reconstruí la línea de tiempo del ataque
automáticamente, en vez de leer el log a ojo. Solo biblioteca estándar.

Uso:
    python3 timeline.py ../../../labs/lab11-forensia/caso/logs/access.log --ip 185.220.101.42
"""
import argparse
import re
import sys

# Formato nginx combined:  IP - - [fecha] "METODO ruta HTTP/x" status ...
LOG_RE = re.compile(r'^(\S+) \S+ \S+ \[([^\]]+)\] "(\S+) (\S+) [^"]*" (\d{3})')


def parsear_linea(linea: str):
    """Devuelve {ip, ts, metodo, ruta, status} o None si la línea no matchea
    (comentarios, tráfico raro)."""
    m = LOG_RE.match(linea)
    if not m:
        return None
    ip, ts, metodo, ruta, status = m.groups()
    return {"ip": ip, "ts": ts, "metodo": metodo, "ruta": ruta, "status": int(status)}


def construir_timeline(path: str, ip: str = None) -> list:
    """Recorre el log, parsea cada línea y devuelve la lista de eventos.
    Si `ip` no es None, filtra solo los eventos de esa IP."""
    eventos = []
    with open(path, encoding="utf-8") as fh:
        for linea in fh:
            evento = parsear_linea(linea)
            if evento is None:
                continue
            if ip is not None and evento["ip"] != ip:
                continue
            eventos.append(evento)
    return eventos


def clasificar_fase(ruta: str) -> str:
    """Mapea una petición a la fase del ataque para etiquetar la timeline.
    Etiquetas: RECON · ENUM · EXPLOIT · RCE · WEBSHELL · EXFIL."""
    r = ruta.lower()
    if "clientes" in r or "exfil" in r:
        return "EXFIL"
    if "shell.php" in r:
        return "WEBSHELL"
    if "/api/reporte" in r or "cmd=" in r:
        return "RCE"
    if "portal-rrhh/login" in r:
        return "EXPLOIT"
    if any(p in r for p in ("/admin", "/login", "/backup", "/portal-rrhh", "/uploads")):
        return "ENUM"
    return "RECON"


def main() -> int:
    ap = argparse.ArgumentParser(description="Timeline forense de un access.log.")
    ap.add_argument("log")
    ap.add_argument("--ip", default=None, help="filtrar por la IP del atacante")
    a = ap.parse_args()
    eventos = construir_timeline(a.log, a.ip)
    print(f"[*] {len(eventos)} eventos" + (f" de {a.ip}" if a.ip else ""))
    for e in eventos:
        print(f"  {e['ts']}  {e['metodo']:4s} {e['ruta']:40s} [{clasificar_fase(e['ruta'])}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
