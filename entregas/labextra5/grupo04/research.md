# Research — Lab Extra 5: JWT inseguro

**Grupo:** 04 · **Integrantes:** [INTEGRANTES.md](INTEGRANTES.md)

**Declaración de uso de IA:** Se utilizó un asistente de IA (Gemini) para estructurar y redactar este análisis a partir de las fuentes públicas citadas.

---

## Opción B — JWT bien hecho (RFC 8725 y OWASP)

### 1. Claims de validación exigidos y qué ataque frena cada uno

Según **RFC 8725** (*JSON Web Token Best Current Practices*), validar únicamente la firma no alcanza: el servidor debe exigir y comprobar explícitamente:

- **`exp` (Expiration Time):** rechaza tokens vencidos; limita la ventana de abuso si un token es filtrado o robado (*replay*).
- **`nbf` (Not Before):** impide aceptar un token antes de su validez prevista.
- **`iss` (Issuer):** verifica que el token haya sido emitido por el servidor de identidad esperado; evita que un token firmado para otro servicio o entorno sea aceptado.
- **`aud` (Audience):** confirma que el token está destinado específicamente a esta API; impide reutilizar tokens válidos de otro servicio (*cross-service token confusion*).

### 2. ¿Cuándo conviene RS256/EdDSA sobre HS256 en microservicios?

- **HS256 (simétrico / HMAC):** la **misma clave secreta** firma y verifica. Si un microservicio solo necesita validar tokens, igual debe poseer el secreto capaz de *forjar* tokens nuevos. Además, con un secreto débil permite crackeo offline como en este lab.
- **RS256 / EdDSA (asimétrico):** el servidor de autenticación mantiene la **clave privada** (única capaz de firmar) y los microservicios solo reciben la **clave pública** (mediante JWKS) para verificar. Conviene siempre en arquitecturas distribuidas o cuando múltiples servicios consumen el JWT, porque comprometer un servicio verificador no permite falsificar tokens.

### 3. ¿Por qué `localStorage` es discutido? (XSS vs. CSRF)

- Guardar el JWT en **`localStorage`** lo deja accesible a cualquier JavaScript que se ejecute en el origen: ante un único fallo de **XSS**, un atacante roba el token con `localStorage.getItem(...)` y lo usa desde cualquier lugar. No sufre CSRF clásico porque el navegador no lo adjunta automáticamente.
- Guardarlo en una **cookie `HttpOnly` + `Secure` + `SameSite=Lax/Strict`** impide que JavaScript lo lea (mitiga el robo directo por XSS), aunque requiere controles anti-CSRF (`SameSite`, verificación de `Origin` o tokens CSRF). Por eso la recomendación habitual para aplicaciones web de navegador es preferir cookies `HttpOnly` endurecidas frente a `localStorage`.

---

## Pregunta de cierre — Rotar a 32 bytes sin limpiar el payload

No: **el problema no queda resuelto**. Rotar el secreto de `mate123` a 32 bytes aleatorios criptográficamente seguros corrige **R2** (forja de `role=admin`) y **R3** (suplantación de `sub=maria`) porque vuelve inviable crackear el secreto offline y firmar tokens propios. Sin embargo, **R1 sigue completamente abierto**: la firma HMAC garantiza *integridad*, no *confidencialidad*. El header y el payload siguen viajando en `base64url`, por lo que cualquiera que observe el token puede decodificar `nota_interna` sin conocer la clave. Para cerrar R1 hay que eliminar cualquier dato sensible de los claims (o usar JWE si realmente necesitara cifrado).

---

## Fuentes

1. Sheffer, Y., Hardt, D., & Jones, M. (2020). *RFC 8725: JSON Web Token Best Current Practices*. IETF. https://www.rfc-editor.org/rfc/rfc8725
2. Jones, M., Bradley, J., & Sakimura, N. (2015). *RFC 7519: JSON Web Token (JWT)*. IETF. https://www.rfc-editor.org/rfc/rfc7519
3. OWASP Foundation. *JSON Web Token for Java Cheat Sheet* / *JWT Security Best Practices*. https://cheatsheetseries.owasp.org/cheatsheets/JSON_Web_Token_for_Java_Cheat_Sheet.html
