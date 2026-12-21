# Informe — Lab Extra 4: Cracking de contraseñas

**Grupo:** 04 · **Integrantes:** [INTEGRANTES.md](INTEGRANTES.md) · **Fecha:** 2026-12-21

**Declaración de uso de IA:** Se utilizó un asistente de IA (Gemini) para implementar las funciones pendientes de [cracker.py](cracker.py), ejecutar el crackeo/descifrado/benchmark y redactar este informe y [research.md](research.md). Los resultados fueron verificados ejecutando `cracker.py` contra `labs/labextra4-cracking/caso/`, midiendo velocidades reales con `time.perf_counter()` y validando los SHA-256 de las 3 flags contra `labs/labextra4-cracking/retos.manifest` (`3/3`). La revisión y los commits corresponden al grupo.

---

## 1. Tabla de resultados

Salidas crudas en `evidencia/salidas/01-crackear-diccionario.txt` y `evidencia/salidas/02-crackear-reglas.txt`.

| Usuario | Algoritmo | ¿Cayó? | Técnica (diccionario / regla) | Contraseña | Intentos / Tiempo |
|---|---|---|---|---|---|
| `operador` | `md5` + salt | Sí | Diccionario literal (R1) | `riverplate` | 8 intentos / `0.0001s` |
| `analista` | `sha256` + salt | Sí | Diccionario literal (R2) | `matecocido` | 11 intentos / `0.0000s` |
| `admin` | `sha256` + salt | Sí | Regla `palabra + "2026"` (`--reglas`, R3) | `phantom2026` | 76 intentos / `0.0002s` |
| `root` | `pbkdf2` (200k) + salt | No | — (cortado tras 5 intentos de prueba) | — | 5 intentos / `0.1901s` |

---

## 2. Medición de velocidad (P1)

Medido en esta máquina importando `hash_de()` desde [cracker.py](cracker.py) con `time.perf_counter()`: `50.000` intentos para `md5` y `sha256`, y `20` intentos para `pbkdf2` (200.000 iteraciones). Salida cruda en `evidencia/salidas/04-benchmark-velocidad.txt` (diccionario de `49` lemmas):

| Algoritmo | Intentos/segundo (esta máquina) | 49 lemmas tardarían… |
|---|---:|---:|
| `md5` | `785.912,7` intentos/s | `0.000062 s` (62 µs) |
| `sha256` | `491.676,4` intentos/s | `0.000100 s` (100 µs) |
| `pbkdf2-200k` | `18,3` intentos/s | `2.672252 s` |

---

## 3. El loot

Salida cruda en `evidencia/salidas/03-descifrar-loots.txt`:

```text
--- operador.enc (--password riverplate) ---
Notas de operador — CONFIDENCIAL
==========================
Recuperaste esto porque la contraseña era débil.
Evidencia: FLAG{crack_diccionario_md5}

--- analista.enc (--password matecocido) ---
Notas de analista — CONFIDENCIAL
==========================
Recuperaste esto porque la contraseña era débil.
Evidencia: FLAG{crack_sha256_diccionario}

--- admin.enc (--password phantom2026) ---
Notas de admin — CONFIDENCIAL
==========================
Recuperaste esto porque la contraseña era débil.
Evidencia: FLAG{crack_reglas_mangling}
```

**Impacto en la empresa ficticia:** cada contraseña débil expone directamente la información confidencial protegida con esa credencial; en particular, `admin` (`phantom2026`) implica compromiso administrativo total del portal y acceso potencial a configuraciones y datos de otros usuarios.

---

## 4. Las flags

| Reto | Flag | Verificación SHA-256 vs `retos.manifest` |
|---|---|---|
| **R1** | `FLAG{crack_diccionario_md5}` | OK |
| **R2** | `FLAG{crack_sha256_diccionario}` | OK |
| **R3** | `FLAG{crack_reglas_mangling}` | OK |

`./ctf status extra4` no se ejecutó en este entorno porque Windows no cuenta con `bash` operativo en esta terminal para correr `./ctf`; las 3 flags se verificaron por SHA-256 contra `labs/labextra4-cracking/retos.manifest` (`3/3`).

---

## 5. Preguntas P1–P5

- **P1. Órdenes de magnitud y GPU:**
  En esta CPU un solo hilo procesa `md5` ≈ `7,9 × 10⁵`/s, `sha256` ≈ `4,9 × 10⁵`/s y `pbkdf2-200k` ≈ `18,3`/s. Entre `md5` y `sha256` hay menos de un orden de magnitud (`~1,6×`), mientras que entre `md5` y `pbkdf2-200k` la diferencia es de **`~42.900×` (~4,6 órdenes de magnitud)** (y frente a `sha256`, `~26.800×`, ~4,4 órdenes). En una GPU con `10⁹` intentos/s para MD5, un diccionario tipo *rockyou* (~14,3 millones) se agota en **~0,014 s**. MD5 y SHA-256 puros no sirven para proteger contraseñas.

- **P2. ¿Para qué sirve el salt si `operador` y `analista` cayeron igual?**
  El salt aleatorio único por usuario **no frena un ataque de diccionario dirigido** contra una contraseña débil, porque el atacante igual conoce el salt en `sombra.txt` y calcula `hash(salt + candidato)`. Lo que **sí bloquea** es:
  1. **Tablas precalculadas (*rainbow tables*):** el atacante no puede reutilizar un diccionario pre-hasheado global.
  2. **Ataque simultáneo multi-cuenta:** dos usuarios con la misma contraseña generan hashes distintos, obligando a invertir trabajo separado por cada cuenta.

- **P3. Política tradicional vs. NIST SP 800-63B:**
  `phantom2026` es una palabra de diccionario más un año (y aun capitalizada, `Phantom2026`, cae con la misma regla de `aplicar_reglas()`). *Observación fiel a la evidencia:* en `sombra.txt` la contraseña real de `admin` es todo minúsculas + año (`phantom2026`), sin mayúscula; pero incluso con mayúscula inicial seguiría cayendo de inmediato porque ese patrón es trivial en cualquier regla de mangling. Lo que falta es prohibir contraseñas comunes/filtradas y patrones predecibles. **NIST SP 800-63B** recomienda priorizar **longitud** (frases de paso) y **verificar contra listas de contraseñas comprometidas**, eliminando reglas rígidas de composición y rotaciones periódicas arbitrarias.

- **P4. Trabajo por intento en `root` y cuenta con 1.000 GPUs:**
  `pbkdf2-200k` ejecuta `200.000` rondas de HMAC-SHA256 por cada candidato. En esta CPU eso equivale a `18,3` intentos/s (y solo 49 palabras tardan ~`2,7 s`; un *rockyou* de `1,43 × 10⁷` palabras tardaría ~9 días en un solo hilo). Suponiendo `1.000` GPUs capaces de ~`10⁵` intentos/s cada una para PBKDF2-SHA256 (200k iteraciones, ~`10⁸` intentos/s agregados), un diccionario chico de `1,43 × 10⁷` sí podría probarse en fracciones de segundo si la clave fuera de diccionario; pero contra una clave aleatoria de 19 caracteres como la de `root` (entropía > 100 bits, espacio `> 10³⁵` si asumimos ~90 símbolos), incluso `10⁸` intentos/s requeriría `> 10¹⁹` años (varias órdenes de magnitud sobre la edad del universo).

- **P5. Respuesta de incidente en PhantomCorp (en orden):**
  1. **Gestión / contención inicial (no técnica):** activar el protocolo de incidentes, informar a dirección/legal y evaluar obligaciones de notificación de brecha.
  2. **Contención técnica:** revocar sesiones/tokens activos, aislar el vector por el que se looteó `sombra.txt` y forzar reseteo de contraseñas empezando por `admin`, `operador` y `analista` (y también `root` por precaución tras la exfiltración del volcado).
  3. **Erradicación y verificación:** confirmar ausencia de persistencia o accesos no autorizados con las credenciales comprometidas.
  4. **Remediación estructural:** migrar el almacenamiento de contraseñas a un KDF moderno con salt único, habilitar MFA y bloquear contraseñas filtradas.

---

## 6. Conclusión

**Política de almacenamiento para PhantomCorp:** reemplazar MD5/SHA-256 inmediatamente por **Argon2id** (o **PBKDF2-HMAC-SHA256** con ≥ 600.000 iteraciones si solo hay stdlib), siempre con salt aleatorio único ≥ 16 bytes y comparación en tiempo constante (`hmac.compare_digest`). Exigir longitud mínima (≥ 12–15 caracteres), verificación contra brechas conocidas (k-anonymity) y MFA en cuentas privilegiadas. Forzar cambio inmediato a las cuentas con hashes heredados débiles (`md5`/`sha256`) y re-hashear en el próximo login sin exponer contraseñas en claro.
