# Research — Lab Extra 4: Cracking de contraseñas

**Grupo:** 04 · **Integrantes:** [INTEGRANTES.md](INTEGRANTES.md)

**Declaración de uso de IA:** Se utilizó un asistente de IA (Gemini) para estructurar y redactar este análisis a partir de las fuentes públicas citadas.

---

## Opción A — Un volcado real: LinkedIn (2012)

En junio de 2012 se publicó un volcado de aproximadamente **6,5 millones de hashes** de LinkedIn en un foro ruso; años después (2016) se confirmó que la filtración completa involucraba más de **100 millones de credenciales** (registrada en Have I Been Pwned).

### 1. ¿Qué algoritmo usaba el sitio? ¿Con salt?

Usaba **SHA-1 puro, sin salt**. SHA-1 es una función criptográfica diseñada para verificar integridad a alta velocidad, no para almacenar contraseñas. La ausencia de salt hizo que dos usuarios con la misma contraseña tuvieran exactamente el mismo hash.

### 2. ¿Qué porcentaje terminó crackeado y en cuánto tiempo?

En cuestión de horas/días tras la filtración de 2012, investigadores y atacantes habían revertido la mayoría de las contraseñas comunes del dump inicial (más del **60 %** en los primeros días y por encima del **90 %** con el correr del tiempo al combinar diccionarios y reglas).

### 3. ¿Qué habría cambiado con el algoritmo correcto?

Con un **salt aleatorio único por usuario** se habrían eliminado las *rainbow tables* y la posibilidad de crackear millones de cuentas repetidas con un solo cálculo. Y si además se hubiera empleado un KDF lento y/o resistente a memoria (**PBKDF2** con alto número de iteraciones, **bcrypt** o **Argon2id**), el costo por intento habría crecido en varios órdenes de magnitud, reduciendo drásticamente la cantidad de contraseñas recuperables en el mismo tiempo.

---

## Pregunta de cierre — NIST SP 800-63B y *k-anonymity* (HIBP)

NIST SP 800-63B recomienda comprobar las contraseñas nuevas contra listas de contraseñas previamente filtradas en lugar de imponer reglas rígidas de composición (mayúscula + número + símbolo), que suelen empujar a patrones predecibles como `phantom2026`.

**Have I Been Pwned (Pwned Passwords)** permite hacer esa verificación sin revelar la contraseña usando el modelo de **k-anonymity**:

1. El cliente calcula localmente el hash `SHA-1(password)`.
2. Envía **únicamente los primeros 5 caracteres hexadecimales** del hash a la API (`/range/<prefijo>`).
3. El servidor devuelve todos los sufijos SHA-1 que comparten ese prefijo (centenares de coincidencias) junto con su conteo de apariciones en brechas.
4. El cliente busca localmente si el sufijo completo está en esa lista.

Así, el servicio nunca recibe ni la contraseña en claro ni su hash completo (no puede identificar cuál de los cientos de hashes buscaba el cliente), y la política bloquea contraseñas reales ya comprometidas independientemente de si tienen mayúsculas o símbolos.

---

## Fuentes

1. NIST. *Special Publication 800-63B: Digital Identity Guidelines — Authentication and Lifecycle Management*. https://pages.nist.gov/800-63-3/sp800-63b.html
2. Have I Been Pwned. *Pwned Passwords API (k-anonymity)*. https://haveibeenpwned.com/API/v3#PwnedPasswords
3. Hunt, T. *Observations and Thoughts on the LinkedIn Data Breach (2016)* / catálogo de brechas. https://haveibeenpwned.com/Breaches
4. OWASP Foundation. *Password Storage Cheat Sheet*. https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html
