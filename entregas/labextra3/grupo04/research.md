# Research — Lab Extra 3: Defendé PhantomCorp

**Grupo:** 04 · **Integrantes:** [INTEGRANTES.md](INTEGRANTES.md)

**Declaración de uso de IA:** Se utilizó un asistente de IA (Gemini) para estructurar la síntesis y redacción de este documento a partir de las guías públicas citadas y los parches implementados en `objetivo/server.py`.

---

## Opción A — Guías de hardening reales

Se tomaron como referencia las guías de la **OWASP Cheat Sheet Series** (*SQL Injection Prevention*, *HTTP Headers* y *REST Security*).

### 1. ¿Cuáles de las 5 defensas del lab aparecen en la guía y con qué nombre?

- **D1 (banner `Server`):** en *HTTP Headers Cheat Sheet* aparece como **Information Leakage / Server Header** (se recomienda suprimir o generalizar el encabezado `Server` y cabeceras similares para evitar fingerprinting de versiones).
- **D2 (`/api/status` en producción):** en *REST Security* y *Error Handling* se corresponde con **Disable Debug / Diagnostic Endpoints in Production** (no exponer información interna de rutas, PID ni configuración).
- **D3 (`/backup` y `robots.txt`):** se relaciona con **Access Control / Sensitive Data Exposure** (OWASP Top 10 A01:2021) y **Force Browsing Prevention**; `robots.txt` no es un mecanismo de control de acceso.
- **D4 (`/login` SQLi):** en *SQL Injection Prevention Cheat Sheet* aparece como **Parameterized Queries (Prepared Statements)** como defensa primaria #1.
- **D5 (`/descargar` path traversal):** en *Input Validation* y *File Upload Cheat Sheet* aparece como **Path Traversal Prevention / Canonicalization and Directory Containment** (resolver la ruta canónica y verificar que permanezca dentro del directorio permitido).

### 2. ¿Qué control recomienda la guía que el lab no cubre y cómo se implementaría en `server.py` (stdlib)?

El lab almacena la contraseña de `admin` en **texto plano** en SQLite y la compara directamente (`password = ?`). OWASP (*Password Storage Cheat Sheet*) recomienda almacenar solo un hash lento con salt aleatorio por usuario y comparación en tiempo constante. En `server.py` (stdlib) se implementaría con `hashlib.pbkdf2_hmac("sha256", pwd.encode(), salt, 200_000)` y `hmac.compare_digest(calculado, guardado)`, además de agregar cabeceras defensivas (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`).

### 3. ¿Qué es *defense in depth* y cómo se aplica a D3?

*Defense in depth* (defensa en profundidad) consiste en superponer controles independientes para que la falla de uno no comprometa el sistema. En D3:

1. No publicar ni dejar backups dentro de la aplicación web en producción (eliminación de la superficie).
2. Si un recurso administrativo debe existir, exigir autenticación y autorización estricta (401/403).
3. No enumerarlo en `robots.txt` (solo como capa adicional para no facilitar descubrimiento automático).

Así, incluso si un usuario descubre la ruta por diccionario, el servidor no le entrega los datos.

---

## Pregunta de cierre — Escáneres automáticos

El script `verificar-defensa.py` cumple el rol de un **escáner de vulnerabilidades automatizado** equivalente en escala reducida a **Nessus**, **OpenVAS** o **nuclei**: envía un conjunto fijo de pruebas conocidas (payloads de SQLi, path traversal, revisión de headers y rutas expuestas) y reporta si cada patrón dispara una condición vulnerable.

- **Qué SÍ demuestra:** que los vectores conocidos y codificados en sus reglas no responden como vulnerables en ese instante (excelente para detección rápida y no regresión en CI).
- **Qué NO puede demostrar:** la **ausencia total de vulnerabilidades**. No reemplaza la revisión de código ni el testing manual porque no detecta fallas de lógica de negocio, variantes no contempladas (por ejemplo, doble URL-encoding o symlinks si solo prueba `../`), ni parches cosméticos pensados para engañar una firma puntual. Por eso el lab combina el verificador con la revisión del `diff` y la regresión funcional.

---

## Fuentes

1. OWASP Foundation. *SQL Injection Prevention Cheat Sheet*. https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html
2. OWASP Foundation. *HTTP Headers Cheat Sheet*. https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html
3. OWASP Foundation. *Password Storage Cheat Sheet*. https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
4. OWASP Foundation. *Path Traversal* (Attack Guide). https://owasp.org/www-community/attacks/Path_Traversal
