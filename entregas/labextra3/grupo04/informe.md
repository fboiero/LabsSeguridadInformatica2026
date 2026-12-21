# Informe — Lab Extra 3: Defendé PhantomCorp (Hardening)

**Grupo:** 04 · **Integrantes:** [INTEGRANTES.md](INTEGRANTES.md) · **Fecha:** 2026-12-21

**Declaración de uso de IA:** Se utilizó un asistente de IA (Gemini) para aplicar los parches estructurales en [objetivo/server.py](objetivo/server.py), ejecutar las pruebas de verificación/regresión y redactar este informe y [research.md](research.md). Todo resultado fue verificado ejecutando `verificar-defensa.py` (`5/5`), pruebas HTTP de regresión funcional (asserts en OK), validación SHA-256 de las 5 flags contra `labs/labextra3-hardening/retos.manifest` y revisión del diff en `evidencia/salidas/04-diff-server.txt`. La comprensión y los commits corresponden al grupo.

---

## 1. Tabla de defensas (antes → después)

Diff completo en `evidencia/salidas/04-diff-server.txt`. Evidencia cruda en `evidencia/salidas/02-verificador-final.txt` y `evidencia/salidas/03-regresion-funcional.txt`.

| Defensa | Problema / Ataque original | Fix aplicado (estructural) | Verificación (ataque bloqueado) |
|---|---|---|---|
| **D1** | `Server: PhantomServer/2.4.1-debug` revela producto, versión y modo debug | `VERSION = "WebServer"` (`sys_version = ""`) | `header Server: 'WebServer '` — `FLAG{def_banner_neutralizado}` |
| **D2** | `GET /api/status` exponía `debug: true`, ruta `DB` y `pid` | Endpoint eliminado completamente (cae en `else` → `404`) | `GET /api/status -> 404 '404 - no existe'` — `FLAG{def_debug_apagado}` |
| **D3** | `/robots.txt` listaba `/backup` y `/api/status`; `GET /backup` respondía `200` sin auth | `/backup` eliminado (`404`) y `/robots.txt` reducido a `Disallow:` vacío | `GET /backup -> 404; robots menciona /backup: False` — `FLAG{def_rutas_blindadas}` |
| **D4** | Concatenación SQL en `/login` permitía bypass (`admin'--` y `' OR 1=1 --`) | Consulta parametrizada con `?` + `html.escape(row[0])` + `try/finally: db.close()` | `bypass admin'--: bloqueado; OR 1=1: bloqueado` — `FLAG{def_sqli_parametrizado}` |
| **D5** | `DESCARGAS + "/" + nombre` permitía path traversal (`../../../../etc/passwd`) | Confinamiento con `os.path.realpath` + `os.path.commonpath` + `os.path.isfile` | `traversal /etc/passwd`, `%2e%2e%2f` y `....//` → `404` — `FLAG{def_traversal_bloqueado}` |

*Nota de portabilidad:* se reemplazó `/tmp` hardcodeado por `tempfile.gettempdir()` en `objetivo/server.py` para que funcione igual en Linux y Windows sin modificar el objetivo original del repo.

---

## 2. Regresión funcional

Se levantó [objetivo/server.py](objetivo/server.py) en `127.0.0.1:18343` y se probaron las rutas legítimas y variantes adicionales de D5 (salida completa en `evidencia/salidas/03-regresion-funcional.txt`):

```text
GET /: HTTP 200 | Server='WebServer ' | body='<h1>PhantomCorp</h1><p>Portal de empleados.</p>'
GET /robots.txt: HTTP 200 | Server='WebServer ' | body='User-agent: *\nDisallow:'
GET /login (legitimo): HTTP 200 | Server='WebServer ' | body='<h1>Bienvenido, admin</h1>'
GET /login (invalido): HTTP 401 | Server='WebServer ' | body='<h1>Credenciales inválidas</h1>'
GET /descargar?archivo=manual.txt: HTTP 200 | Server='WebServer ' | body='Manual de la intranet PhantomCorp.'
GET /descargar (traversal ../ directo): HTTP 404 | Server='WebServer ' | body='no encontrado'
GET /descargar (traversal %2e%2e%2f): HTTP 404 | Server='WebServer ' | body='no encontrado'
GET /descargar (traversal ....//): HTTP 404 | Server='WebServer ' | body='no encontrado'
GET /api/status: HTTP 404 | Server='WebServer ' | body='404 - no existe'
GET /backup: HTTP 404 | Server='WebServer ' | body='404 - no existe'
ASSERTS: OK (sin regresion funcional y variantes bloqueadas)
```

---

## 3. Evidencia de progreso

### Verificador inicial (referencia vulnerable)
Guardado en `evidencia/salidas/01-verificador-inicial.txt`. En Windows el `server.py` original no pudo iniciar porque `DB = "/tmp/phantom_hardening.db"` requiere `/tmp` (inexistente por defecto en Windows), provocando `WinError 10061` y falsos positivos (`4/5`). **En Linux/Docker** (donde existe `/tmp`), el objetivo vulnerable original falla `0/5`. Se deja constancia explícita de esa limitación del entorno local en lugar de presentar ese `4/5` como un resultado válido.

### Verificador final (copia endurecida — `5/5`)
Comando: `python3 labs/labextra3-hardening/verificar-defensa.py --dir entregas/labextra3/grupo04/objetivo` (`evidencia/salidas/02-verificador-final.txt`):

```text
== Lab Extra 3 · verificación de defensas ==
Objetivo bajo prueba: entregas/labextra3/grupo04/objetivo\server.py

  ✓ D1 — ataque BLOQUEADO  (header Server: 'WebServer ')
      flag: FLAG{def_banner_neutralizado}
  ✓ D2 — ataque BLOQUEADO  (GET /api/status -> 404 '404 - no existe')
      flag: FLAG{def_debug_apagado}
  ✓ D3 — ataque BLOQUEADO  (GET /backup -> 404; robots menciona /backup: False)
      flag: FLAG{def_rutas_blindadas}
  ✓ D4 — ataque BLOQUEADO  (bypass admin'--: bloqueado; OR 1=1: bloqueado)
      flag: FLAG{def_sqli_parametrizado}
  ✓ D5 — ataque BLOQUEADO  (traversal /etc/passwd -> 404 (bloqueado))
      flag: FLAG{def_traversal_bloqueado}

5/5 defensas correctas.
Objetivo endurecido. Entregá las 5 flags y escribí el informe.
```

Las 5 flags fueron validadas por SHA-256 contra `labs/labextra3-hardening/retos.manifest` (`5/5` coincidentes). `./ctf status extra3` no se ejecutó porque en esta terminal Windows no hay `bash` utilizable para correr `./ctf`.

---

## 4. Preguntas P1–P5

- **P1. Antes / después completo (D5 — Path Traversal):**
  - *Antes (vulnerable):* `ruta = DESCARGAS + "/" + nombre` abría directamente el path pedido sin validar la raíz, permitiendo salir de `DESCARGAS` con `GET /descargar?archivo=../../../../etc/passwd` (lectura de `/etc/passwd` en Linux).
  - *Parche (diff en `evidencia/salidas/04-diff-server.txt`):*
    ```diff
    -            ruta = DESCARGAS + "/" + nombre
    -            try:
    -                with open(ruta, "rb") as fh:
    -                    self._txt(200, fh.read(8192).decode("utf-8", "ignore"))
    -            except Exception:
    -                self._txt(404, "no encontrado")
    +            base = os.path.realpath(DESCARGAS)
    +            ruta = os.path.realpath(os.path.join(base, nombre))
    +            try:
    +                en_base = os.path.commonpath([base, ruta]) == base
    +            except ValueError:
    +                en_base = False
    +            if not nombre or not en_base or ruta == base or not os.path.isfile(ruta):
    +                self._txt(404, "no encontrado")
    +                return
    +            with open(ruta, "rb") as fh:
    +                self._txt(200, fh.read(8192).decode("utf-8", "ignore"))
    ```
  - *Después (bloqueado):* `../../../../etc/passwd`, `%2e%2e%2f%2e%2e%2fetc%2fpasswd` y `....//....//etc/passwd` devuelven `HTTP 404 | body='no encontrado'`, mientras que `manual.txt` sigue devolviendo `HTTP 200`.

- **P2. D3 — `robots.txt` vs. proteger/eliminar la ruta:**
  Sacar `/backup` de `robots.txt` solo evita anunciarla a crawlers (incluso quienes leen `robots.txt` para enumerar), pero la ruta sigue respondiendo `200` a cualquiera que la pruebe por diccionario o fuerza bruta. La defensa real es **eliminar `/backup` en producción** (o exigir autenticación/autorización estricta, `401`/`403`). Limpiar `robots.txt` solo complementa como higiene.

- **P3. D1 — Seguridad por oscuridad:**
  Ocultar `PhantomServer/2.4.1-debug` en el header `Server` **no corrige ninguna vulnerabilidad explotable**: no es una defensa real por sí sola. Ayuda marginalmente a reducir ruido y dificultar el fingerprinting automatizado barato (capa menor de *defense in depth*), pero engaña si el equipo cree que por no mostrar versión ya no tiene que parchear el software.

- **P4. D4 — Por qué `user.replace("'", "")` no alcanza:**
  1. Solo filtra un carácter en `user` y olvida `pwd` (también vulnerable).
  2. Existen payloads sin comilla simple según el contexto SQL (inyecciones numéricas, escapes con barra invertida, comentarios, codificaciones).
  3. Muta silenciosamente entradas legítimas (ej. apellidos como `O'Connor`).
  La **consulta parametrizada (`?`)** es la solución estructural porque separa en el protocolo del motor SQL la *sintaxis de la consulta* de los *datos*: el parámetro jamás puede interpretarse como código SQL.

- **P5. Ranking de gravedad e impacto:**
  1. **D4 — SQL Injection en `/login` (Crítica):** permite bypass total de autenticación hacia `admin`, y en un esquema más amplio, lectura/modificación de toda la base de datos.
  2. **D5 — Path Traversal en `/descargar` (Alta/Crítica):** lectura arbitraria de archivos del servidor (configuraciones, `.env`, claves, código fuente, `/etc/passwd`).
  3. **D3 — `/backup` expuesto sin auth (Alta):** acceso directo a volcados/dumps con datos sensibles.
  4. **D2 — `/api/status` debug en producción (Media):** filtra rutas internas, PID y entorno, facilitando otros ataques.
  5. **D1 — Banner `Server` con versión (Baja):** exposición de información útil para reconocimiento, sin impacto directo de explotación.

  *Para gerencia:* D4 es prioridad #1 porque anula el control de acceso principal de la aplicación con una sola petición HTTP sin credenciales previas, exponiendo datos corporativos y habilitando la toma de control de cuentas administrativas.

---

## 5. Conclusión

Arreglar PhantomCorp es conceptualmente más exigente que romperla: para atacar alcanzó con un solo fallo (`admin'--` o `../`), pero endurecerla obligó a eliminar superficies enteras (`/backup`, `/api/status`), aplicar soluciones estructurales en lugar de filtros de texto (`?` en SQL, `realpath` + `commonpath` en archivos) y validar que la aplicación legítima siguiera operando sin regresiones.
