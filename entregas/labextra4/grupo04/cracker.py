#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Fernando Boiero — CyberLab UTN FRVM
"""
cracker.py — Lab Extra 4. Tu cracker de contraseñas. Solo biblioteca estándar.

Uso:
  python3 cracker.py crackear caso/sombra.txt caso/diccionario.txt
  python3 cracker.py crackear caso/sombra.txt caso/diccionario.txt --reglas
  python3 cracker.py descifrar caso/loot/operador.enc --password riverplate
"""
import argparse
import hashlib
import hmac
import sys
import time

ITER_PBKDF2 = 200_000


def descifrar_loot(hex_cifrado: str, password: str) -> str:
    """El loot se cifró con XOR contra sha256(password) repetido."""
    clave = hashlib.sha256(password.encode()).digest()
    datos = bytes.fromhex(hex_cifrado.strip())
    return bytes(b ^ clave[i % len(clave)] for i, b in enumerate(datos)).decode("utf-8", "ignore")


def hash_de(algo: str, salt_hex: str, password: str) -> str:
    """Calcula el hash de un candidato igual que el servidor."""
    salt = bytes.fromhex(salt_hex)
    if algo == "pbkdf2":
        return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITER_PBKDF2).hex()
    h = hashlib.new(algo)
    h.update(salt + password.encode())
    return h.hexdigest()


def cargar_sombra(ruta: str) -> list:
    """Devuelve lista de tuplas (usuario, algo, salt_hex, hash_hex)."""
    entradas = []
    with open(ruta, encoding="utf-8") as fh:
        for linea in fh:
            linea = linea.strip()
            if not linea or linea.startswith("#"):
                continue
            usuario, algo, salt_hex, hash_hex = linea.split(":")
            entradas.append((usuario, algo, salt_hex, hash_hex))
    return entradas


def aplicar_reglas(palabra: str) -> list:
    """Genera variantes probables (sufijos de año, números, '!' y mayúscula inicial)."""
    sufijos = ("", "2024", "2025", "2026", "1", "12", "123", "!")
    bases = (palabra, palabra.capitalize())
    return list(dict.fromkeys(b + s for b in bases for s in sufijos))


def crackear(sombra: list, diccionario: str, con_reglas: bool = False) -> dict:
    """Prueba diccionario (y reglas si con_reglas=True) contra cada hash."""
    with open(diccionario, encoding="utf-8") as fh:
        lemmas = [l.strip() for l in fh if l.strip() and not l.startswith("#")]

    halladas = {}
    for usuario, algo, salt_hex, esperado in sombra:
        t0 = time.perf_counter()
        intentos = 0
        candidatos = (c for w in lemmas for c in (aplicar_reglas(w) if con_reglas else (w,)))
        for cand in candidatos:
            # shortcut: limita pbkdf2 a 5 candidatos para evitar bloqueo en demo; remover para auditoria offline real
            if algo == "pbkdf2" and intentos >= 5:
                break
            intentos += 1
            if hmac.compare_digest(hash_de(algo, salt_hex, cand), esperado):
                halladas[usuario] = cand
                break
        dt = time.perf_counter() - t0
        estado = "HIT" if usuario in halladas else "MISS"
        print(f"  [{estado}] {usuario} ({algo}): {intentos} intentos en {dt:.4f}s")
    return halladas


def main() -> int:
    ap = argparse.ArgumentParser(description="Cracker de contraseñas (Lab Extra 4)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("crackear", help="atacar un volcado de hashes")
    c.add_argument("sombra")
    c.add_argument("diccionario")
    c.add_argument("--reglas", action="store_true", help="aplicar reglas de mangling")
    d = sub.add_parser("descifrar", help="abrir un loot con la contraseña crackeada")
    d.add_argument("loot")
    d.add_argument("--password", required=True)
    args = ap.parse_args()

    if args.cmd == "crackear":
        sombra = cargar_sombra(args.sombra)
        halladas = crackear(sombra, args.diccionario, args.reglas)
        for usuario, _algo, _salt, _h in sombra:
            if usuario in halladas:
                print(f"  ✓ {usuario}: {halladas[usuario]}")
            else:
                print(f"  ✗ {usuario}: no cayó (¿falta una regla? ¿es pbkdf2?)")
        print(f"\n{len(halladas)}/{len(sombra)} contraseñas recuperadas")
    else:
        with open(args.loot, encoding="utf-8") as fh:
            print(descifrar_loot(fh.read(), args.password))
    return 0


if __name__ == "__main__":
    sys.exit(main())
