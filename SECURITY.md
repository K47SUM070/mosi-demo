# Seguridad y Distribución — MOSI ASSIST 4.0 PUBLIC PREVIEW

## Resumen de Arquitectura de Seguridad

### Principios Fundamentales
1. **Local-First**: Todo funciona offline por defecto. La red es opt-in explícita.
2. **Zero Trust**: Ninguna operación externa ocurre sin autorización Guardian.
3. **No Secrets in Code**: Nunca hay API keys, passwords, claves en código ni config compartida.
4. **Aislamiento de Datos**: Edición PUBLIC usa almacenamiento independiente de PERSONAL.
5. **Transparencia**: Payloads completos visibles antes de autorizar. Auditoría inmutable.

---

## Proveedores de IA — Estado de Validación

| Proveedor | Transporte | Validación Externa | Estado |
|-----------|------------|-------------------|--------|
| **DEMO OFFLINE** | Local (sin red) | N/A | ✅ Funcional |
| **OpenCode** | CLI `--standalone` | **Aislamiento NO verificado independientemente** | 🔍 Solo descubrimiento |
| **NVIDIA NIM** | HTTP/SSE (OpenAI-compat) | **Pendiente** — Requiere tu API Key | ✅ Inferencia completa |
| OpenAI / Anthropic / Ollama | Solo detección | ❌ No implementado | 🔒 Bloqueado |

### OpenCode — Solo Descubrimiento (Inference DESHABILITADA)
- `--standalone`: Servidor privado, sin servicio background compartido
- Directorio de trabajo temporal: sin acceso a repos/archivos privados
- Sin shell, sin prompt en argv, sin secretos en argv
- Sin tools/plugins/MCP habilitados (restricciones via permissions)
- Sesión dedicada por conversación
- **⚠ LIMITACIÓN**: El aislamiento `--standalone` **no ha sido verificado independientemente**. La inferencia (chat) está **DESHABILITADA** en PUBLIC PREVIEW 4.0. Solo funciona el descubrimiento de modelos (`opencode --standalone models`).
- Modelos gratuitos verificados (13): `opencode/deepseek-v4.1-flash-free`, `opencode/big-pickle`, `opencode/flint-40b-free`, etc.

### NVIDIA NIM — Inferencia Completa (Tu API Key)
- Endpoint oficial único: `https://integrate.api.nvidia.com/v1`
- Tu API Key se guarda **solo en Vault de sesión** (memoria RAM, no disco)
- **FREE ONLY** rechaza modelos sin evidencia verificable de gratuidad
- **MANUAL** permite modelos de precio no confirmado (bajo tu responsabilidad)
- Guardian muestra: proveedor, modelo, destino, payload íntegro, modalidad, límites
- Límites locales: 256KB input, 4096 tokens output

---

## Guardian Public — Sistema de Autorización

### Capacidad de Autorización
Cada operación externa requiere una **capacidad Guardian** de un solo uso:
- **UUID único** ligado a: proveedor, modelo, destino, payload, modalidad, límites
- **Alcance exacto**: Solo ese contenido, no prompts futuros
- **Expiración**: Configurable (default: sesión)
- **Revocación**: Inmediata via "REVOCAR PERMISOS" en AI Center

### Niveles de Riesgo
| Nivel | Descripción | Acción |
|-------|-------------|--------|
| `LOW` | Descubrimiento catálogo, modelos locales | Pre-autorizable |
| `MEDIUM` | Inferencia texto, streaming | Autorización por defecto |
| `HIGH` | Modelos con herramientas, archivos, red | Requiere confirmación explícita |

### Registro de Auditoría
- **Qué se guarda**: Timestamp, acción, proveedor, riesgo, decisión, alcance, costo
- **Qué NO se guarda**: Payload, API Keys, contenido de prompts/respuestas
- **Ubicación**: `~/.local/share/mosi-public-demo/guardian_audit.db` (SQLite público)
- **Exportable**: Panel GUARDIAN → "Exportar auditoría"

---

## Secure Vault — Almacenamiento de Credenciales (Solo Sesión)

### Cifrado
- **Algoritmo**: Fernet (AES-128-CBC + HMAC-SHA256)
- **Derivación**: PBKDF2-HMAC-SHA256, **600,000 iteraciones**
- **En memoria**: Claves derivadas solo en RAM durante sesión desbloqueada

### Operación (PUBLIC PREVIEW: Solo Sesión)
- **Modo**: **Solo memoria (RAM)** — No hay archivo `vault.enc` en disco
- **Autobloqueo**: 300 segundos (5 min) por defecto, configurable
- **Clave maestra**: Solo en memoria durante sesión desbloqueada
- **Al cerrar MOSI**: Credenciales borradas automáticamente
- **Python**: No garantiza borrado seguro de strings en memoria
- **Sin keyring**: No usa integración con gestor de credenciales del sistema

### Qué NO Hace el Vault
- ❌ No lee credenciales del entorno (.env, keyring, etc.)
- ❌ No conecta automáticamente a proveedores
- ❌ No comparte claves entre ediciones (PUBLIC vs PERSONAL)
- ❌ No envía claves en payloads, logs, prompts, notas
- ❌ **No persiste en disco** (PUBLIC PREVIEW)

---

## Almacenamiento de Datos de Usuario

### Directorios Independientes
| Plataforma | Directorio PUBLIC |
|------------|-------------------|
| Linux | `~/.local/share/mosi-public-demo/` |
| Windows | `%LOCALAPPDATA%\mosi-public-demo\` |

### Contenido
| Archivo | Tipo | Cifrado | Contenido |
|---------|------|---------|-----------|
| `mosi_public_demo.db` | SQLite | ❌ Público | Notas, Knowledge, Misiones, Chats (opt-in) |
| `guardian_audit.db` | SQLite | ❌ Público | Metadatos autorizaciones |
| `settings.ini` | QSettings | ❌ Público | Preferencias UI, geometría, layout |

**NO hay**: `vault.enc` (vault persistente deshabilitado), credenciales en disco, datos personales del desarrollador.

### Chats — Opt-In Explícito
- El archivo de conversaciones **está desactivado por defecto**
- Se activa en AI Center → "Archivar conversaciones localmente"
- SQLite **público sin cifrar** — No guardar datos sensibles en chats

---

## Protección de Datos Personales

### Exclusión Estricta (Auditoría Pre-Publicación)
Los siguientes **NUNCA** se incluyen en releases:
- [x] API Keys (NVIDIA, OpenAI, Anthropic, etc.)
- [x] Passwords / Recovery Keys
- [x] Vaults personales (`mosi` repo privado)
- [x] Bases de datos SQLite personales
- [x] Logs personales / Historial privado
- [x] Datos de clientes / Proyectos reales
- [x] Archivos `.env` / `.env.*`
- [x] Credenciales de servicios (GitHub, Docker, Cloud)
- [x] Claves SSH / Certificados / `.pem` / `.key`
- [x] Historial Git del repo privado (`K47SUM070/mosi`)

### Verificación Automática (CI)
- `git-secrets` / `truffleHog` en workflows
- Revisión manual de `git ls-files` antes de tag
- `.gitignore` incluye: `*.db`, `*.enc`, `*.key`, `*.pem`, `.env*`, `build/`, `dist/`, `*.zip`, `*.sha256`

---

## Licencias y Redistribución (Binarios)

### Dependencias Principales
| Paquete | Licencia | Nota |
|---------|----------|------|
| Python 3.12 | PSF-2.0 | Incluido en binario |
| PyQt6 | GPL-3.0 + excepciones | Requiere distribución código fuente o licencia comercial |
| Qt6 (libqt6core6t64) | LGPL-3.0 / GPL-3.0 + excepciones | Revisar plugins de plataforma incluidos |
| aiohttp | Apache-2.0 | OK |
| psutil | BSD-3-Clause | OK |
| cryptography | Apache-2.0 / BSD | OK |
| PyInstaller bootloader | GPL-3.0 + excepción | Incluido en ejecutable |

### Obligaciones GPL (PyQt6/Qt)
Para distribuir binarios con PyQt6:
1. **Opción A**: Licencia comercial Qt (The Qt Company)
2. **Opción B**: Cumplir GPL-3.0:
   - Distribuir código fuente completo correspondiente
   - Incluir avisos de licencia
   - Permitir relink/reemplazo de bibliotecas LGPL
   - Proporcionar instrucciones de recompilación

### Avisos de Terceros
Ver [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) para inventario completo.

---

## Reporte de Vulnerabilidades

**No publiques issues con secretos.** Para reportar:
1. Usa contenido sintético, versión, pasos reproducibles
2. Sin claves, prompts privados, headers HTTP
3. Email: security@k47sum070.dev (o GitHub Security Advisories)

---

## Checklist Pre-Release (v4.0.0-public-preview)

- [x] Auditoría 100% archivos rastreados (`git ls-files`)
- [x] `.gitignore` cubre secrets, DBs, Vaults, builds, zips
- [x] Directorio datos PUBLIC independiente (`mosi-public-demo`)
- [x] Vault usa PBKDF2 600k iteraciones
- [x] Guardian registra solo metadatos
- [x] Chats opt-in, SQLite público documentado
- [x] OpenCode aislamiento NO verificado — inference DESHABILITADA
- [x] NVIDIA endpoint oficial hardcodeado
- [x] FREE ONLY bloquea sin evidencia
- [x] AUTO/COUNCIL deshabilitados
- [x] Licencias revisadas (PyQt6/Qt GPL)
- [x] THIRD_PARTY_NOTICES.md generado
- [x] SHA256SUMS.txt en releases
- [x] Repo destino: `K47SUM070/mosi-demo` (PUBLIC)
- [x] Repo privado `K47SUM070/mosi` intacto
- [x] Vault solo sesión (sin vault.enc en disco)
- [x] 145 tests passing, 31 skipped

---

**MOSI ASSIST 4.0 PUBLIC PREVIEW**  
*Your models. Your knowledge. Your intelligence.*  
**Cooperation over competition.**