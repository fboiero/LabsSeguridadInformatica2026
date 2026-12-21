# Mini-research — Laboratorio 11

**Tema elegido:**
- [ ] **A.** Volatility 3: cómo se captura un volcado de RAM (LiME, avml) y qué plugins se usan para procesos, red y credenciales.
- [x] **B.** Orden de volatilidad (RFC 3227) y por qué define el orden de captura.
- [ ] **C.** Cadena de custodia: requisitos legales y por qué una evidencia mal manejada se cae en un juicio.
- [ ] **D.** IOCs y su ciclo de vida: cómo se comparten (STIX/TAXII, MISP) y cómo se usan para detectar el mismo ataque en otros sistemas.

## Desarrollo

El **orden de volatilidad** establece la secuencia en la que deben adquirirse las evidencias digitales durante la respuesta a un incidente, comenzando por las más efímeras (que se pierden en segundos o al desconectar la energía) y terminando por las más persistentes. La referencia estándar de la industria es el **RFC 3227** (*Guidelines for Evidence Collection and Archiving*), que propone el siguiente orden general de mayor a menor volatilidad:

1. Registros y caché del procesador.
2. Tabla de enrutamiento, caché ARP, tabla de procesos, estadísticas del kernel y memoria RAM.
3. Sistemas de archivos temporales (`/tmp`, archivos en uso).
4. Disco duro (almacenamiento persistente).
5. Registros remotos y datos de monitoreo de red externos.
6. Configuración física y topología de red.
7. Medios de archivo y backups.

Este orden existe por dos razones prácticas y técnicas. Primero, **maximizar la evidencia recuperable**: si un respondedor apaga el servidor o ejecuta un reinicio antes de capturar la RAM, destruye irreversiblemente procesos activos, conexiones de red abiertas, shells en ejecución, comandos borrados del historial y claves de cifrado residentes en memoria. Segundo, **minimizar la alteración** (principio de Locard en sentido inverso): toda acción de captura sobre un sistema vivo modifica algo de su estado (por ejemplo, lanzar comandos genera procesos y modifica accesos en disco), por lo que conviene obtener primero aquello que cambia más rápido usando herramientas estáticas y confiables, y calcular hashes SHA-256 de inmediato para sellar la cadena de custodia.

En el caso de `phantomcorp-web` (Laboratorio 11), aplicar el RFC 3227 explica directamente por qué fue posible reconstruir el ataque completo:
- Aunque el atacante ejecutó `history -c` para borrar sus huellas en disco, la captura de **memoria** preservó `bash_history.txt`, el proceso `nc 45.13.37.7 4444` (PID `1490`) y la conexión TCP `ESTABLISHED` al C2.
- Posteriormente, el **disco** aportó persistencia (`/etc/cron.d/phantom-maint`), el webshell (`/var/www/uploads/shell.php`), el binario SUID (`/usr/local/bin/system-check`) y el usuario backdoor (`phantom-svc`).
- Finalmente, los **logs** permitieron fechar el ingreso inicial (`access.log`), y la verificación de custodia detectó la alteración de `auth.log`.

## Fuentes

1. Brezinski, D., & Killalea, T. (2002). *RFC 3227: Guidelines for Evidence Collection and Archiving*. IETF. https://www.rfc-editor.org/rfc/rfc3227
2. Kent, K., Chevalier, S., Grance, T., & Dang, H. (2006). *NIST Special Publication 800-86: Guide to Integrating Forensic Techniques into Incident Response*. NIST. https://csrc.nist.gov/publications/detail/sp/800-86/final
3. Volatility Foundation. *Volatility 3 Documentation*. https://volatility3.readthedocs.io/

## Reflexión

Antes del laboratorio es fácil pensar que «con mirar los logs y el disco alcanza». Ver en la práctica que el atacante corre `history -c`, manipula `auth.log` y deja un `nc` vivo en RAM demuestra por qué el orden de volatilidad no es una formalidad teórica: si se captura mal o tarde, se pierde justamente la evidencia que conecta quién entró, qué ejecutó y hacia dónde salió la información.
