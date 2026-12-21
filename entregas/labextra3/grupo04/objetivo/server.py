#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Fernando Boiero — CyberLab UTN FRVM
"""
objetivo/server.py — PhantomCorp endurecido, Lab Extra 3 (hardening).

Defensas aplicadas:
  D1  Banner Server genérico (sin producto ni versión)
  D2  /api/status eliminado en producción (404)
  D3  /backup eliminado (404) y /robots.txt sin rutas sensibles
  D4  /login con consulta SQL parametrizada y salida escapada (HTML)
  D5  /descargar confinado a DESCARGAS mediante realpath + commonpath
"""
import html
import os
import sqlite3
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

VERSION = "WebServer"  # D1: sin producto ni versión

DB = os.path.join(tempfile.gettempdir(), "phantom_hardening.db")
DESCARGAS = os.path.join(tempfile.gettempdir(), "phantom_descargas")


def init_db():
    if os.path.exists(DB):
        os.remove(DB)
    db = sqlite3.connect(DB)
    try:
        db.execute("CREATE TABLE usuarios (user TEXT, password TEXT)")
        db.execute("INSERT INTO usuarios VALUES ('admin', 'sup3r-s3cr3t0')")
        db.commit()
    finally:
        db.close()
    os.makedirs(DESCARGAS, exist_ok=True)
    with open(os.path.join(DESCARGAS, "manual.txt"), "w", encoding="utf-8") as fh:
        fh.write("Manual de la intranet PhantomCorp.\n")


class Handler(BaseHTTPRequestHandler):
    server_version = VERSION  # D1
    sys_version = ""

    def do_GET(self):
        path, _, qs = self.path.partition("?")
        params = parse_qs(qs)

        if path == "/":
            self._html(200, "<h1>PhantomCorp</h1><p>Portal de empleados.</p>")
        elif path == "/robots.txt":
            # D3: no listar rutas sensibles
            self._txt(200, "User-agent: *\nDisallow:\n")
        elif path == "/login":
            # D4: consulta parametrizada (sin interpolación de strings)
            user = params.get("user", [""])[0]
            pwd = params.get("pass", [""])[0]
            db = sqlite3.connect(DB)
            try:
                row = db.execute(
                    "SELECT user FROM usuarios WHERE user = ? AND password = ?",
                    (user, pwd),
                ).fetchone()
            finally:
                db.close()
            if row:
                self._html(200, "<h1>Bienvenido, " + html.escape(row[0]) + "</h1>")
            else:
                self._html(401, "<h1>Credenciales inválidas</h1>")
        elif path == "/descargar":
            # D5: confinamiento real al directorio de descargas
            nombre = params.get("archivo", [""])[0]
            base = os.path.realpath(DESCARGAS)
            ruta = os.path.realpath(os.path.join(base, nombre))
            try:
                en_base = os.path.commonpath([base, ruta]) == base
            except ValueError:
                en_base = False
            if not nombre or not en_base or ruta == base or not os.path.isfile(ruta):
                self._txt(404, "no encontrado")
                return
            with open(ruta, "rb") as fh:
                self._txt(200, fh.read(8192).decode("utf-8", "ignore"))
        else:
            # D2 (/api/status) y D3 (/backup) eliminados: responden 404
            self._txt(404, "404 - no existe")

    def _html(self, code, body):
        self._send(code, body.encode(), "text/html; charset=utf-8")

    def _txt(self, code, body):
        self._send(code, body.encode(), "text/plain; charset=utf-8")

    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    init_db()
    puerto = int(os.environ.get("PORT", "8080"))
    print(f"PhantomCorp (endurecido) en 0.0.0.0:{puerto}")
    ThreadingHTTPServer(("0.0.0.0", puerto), Handler).serve_forever()
