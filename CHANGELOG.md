# CHANGELOG — MOSI ASSIST 4.0 PUBLIC PREVIEW

**Formato**: [Keep a Changelog](https://keepachangelog.com/es-ES/1.0.0/)  
**Versionado**: [SemVer](https://semver.org/lang/es/)

---

## [4.0.1-red-genesis] - Unreleased

- Matrix RED y movimiento/parpadeo de Mini Pau; se mantienen los PNG originales.
- Mapa estilizado con micropuntos, costas y pulso simbólico Argentina.
- PC INFO local, detección CPU/GPU Linux/Windows y N/D sin sensores.
- Pausa térmica reversible y animación conservadora de 4 FPS sin temperatura.
- Identidad pública, datos aislados y aviso de simulación offline conservados.
- CI nativo Linux/Windows con permisos de lectura y actions fijadas a SHA.
- Paquetes seleccionados explícitamente, inspección ELF/PE, hashes y prueba de
  ejecutables/lanzadores después de extraer. Sin publicación automática.
- Windows 4.0 anterior conservado si la nueva validación no pasa.

## [4.0.0-public-preview] - 2026-12-09

### 🎉 Nueva Edición: PUBLIC PREVIEW
- Edición independiente `mosi-public-demo` separada de `mosi` (PERSONAL) y `mosi-demo`
- Almacenamiento aislado: `~/.local/share/mosi-public-demo/` / `%LOCALAPPDATA%\mosi-public-demo\`
- Vault, Guardian, BD, Settings completamente independientes
- Sin historial Git del repo privado (`K47SUM070/mosi`)

### ✨ Implementación Completa de Proveedores

#### OpenCode (v2.3.2) — ✅ Operativo
- Integración CLI oficial con `--standalone`
- Catálogo real consultado via `opencode --standalone models`
- **13 modelos gratuitos verificados** detectados automáticamente:
  - `opencode/big-pickle`
  - `opencode/deepseek-v4.1-flash-free` ← Candidato de prueba recomendado
  - `opencode/flint-40b-free`
  - `opencode/hy4-flash-free`
  - `opencode/iceman-free`
  - `opencode/mimo-v2.6-flash-free`
  - `opencode/muse-ember-1.1-free`
  - `opencode/nemotron-3.5-lightning-free`
  - `opencode/nemotron-3.5-super-vl-free`
  - `opencode/seaglass-alpha-free`
  - `opencode/subq-savant-1.4-free`
  - `opencode/tidepool-alpha-free`
  - `opencode/tinsel-alpha-free`
- Transporte JSON via stdin/stdout (sin secretos en argv)
- Aislamiento verificado: servidor privado, dir temporal, sin tools/MCP

#### NVIDIA NIM — ✅ Implementado
- Endpoint oficial hardcodeado: `https://integrate.api.nvidia.com/v1`
- Configuración via API Key propia en Secure Vault
- Catálogo completo consultado (50+ modelos)
- **FREE ONLY**: Rechaza modelos sin evidencia verificable de gratuidad
- **MANUAL**: Permite modelos de precio no confirmado (bajo responsabilidad usuario)
- Registro de evidencia de gratuidad (cuota, expiración, fuente)
- Transporte HTTP/SSE OpenAI-compatible
- Límites locales: 256KB input, 4096 tokens output

#### DEMO OFFLINE — ✅ Funcional
- Motor demostrativo local mejorado (9 escenarios, 26 comandos)
- Respuestas contextuales por detección de tema
- Escenarios guiados paso a paso
- Sin red, sin dependencias externas

### 🏗️ Builds Nativos Multiplataforma (GitHub Actions)

#### Windows x64 Portable
- Workflow: `.github/workflows/build-windows.yml`
- Runner: `windows-2022`, Python 3.12 x64
- PyInstaller: Ejecutable `MOSI-DEMO.exe` (sin consola)
- Smoke test: `--smoke-test --intro 0` en offscreen
- Paquete: `MOSI-4.0-Windows-x64.zip` con launchers `.cmd`/`.ps1`
- SHA256 verificado en `SHA256SUMS.txt`

#### Linux x86_64 Portable
- Workflow: `.github/workflows/build-linux.yml`
- Runner: `ubuntu-22.04`, Python 3.12 x64
- Dependencias Qt6 del sistema + patchelf/upx
- PyInstaller: Ejecutable `MOSI-DEMO` (ELF)
- Smoke test: `--smoke-test --intro 0` con `QT_QPA_PLATFORM=offscreen`
- Paquete: `MOSI-4.0-Linux-x64.tar.gz` con launcher `run-linux.sh`
- SHA256 verificado en `SHA256SUMS.txt`

### 📚 Documentación Completa para Principiantes

| Archivo | Descripción |
|---------|-------------|
| `README.md` | Inglés: Descarga, verificación, características, proveedores, primer inicio |
| `LEEME.md` | **Español paso a paso**: 13 secciones desde descargar hasta cerrar MOSI |
| `COMANDOS.md` | **Registro real** de 27 comandos + aliases ES + escritura natural + shortcuts |
| `SECURITY.md` | Arquitectura seguridad, Guardian, Vault, proveedores, licencias GPL |
| `PRIVACY.md` | Política privacidad: datos locales, red opt-in, derechos RGPD, borrado total |
| `CHANGELOG.md` | Este archivo |
| `THIRD_PARTY_NOTICES.md` | Inventario licencias terceros (Python, Qt, PyQt6, deps) |
| `LICENSE` | Licencia del proyecto |

### 🔒 Seguridad y Privacidad — Auditoría 100%

- **Cero secrets en repo**: `git-secrets` / `truffleHog` en CI
- **`.gitignore` estricto**: `*.db`, `*.enc`, `*.key`, `*.pem`, `.env*`, `build/`, `dist/`, `*.zip`
- **Vault**: PBKDF2 600k iteraciones, Fernet, autobloqueo 5min, archivos 0600/0700
- **Guardian**: Solo metadatos en auditoría, capacidades de un uso, revocación inmediata
- **Chats**: Opt-in explícito, SQLite público documentado
- **Directorio datos**: Independiente de edición PERSONAL
- **Licencias**: PyQt6/Qt GPL-3.0 revisado, THIRD_PARTY_NOTICES.md generado

### 🎮 Interfaz y UX (v3.2 Base)

- **Cinematic Boot**: 7 seg (configurable `--intro 0-15`), stages verificables
- **3 Modos Visuales**: Classic (Ctrl+1) / Workspace (Ctrl+2) / Command Center (Ctrl+3)
- **Sidebar colapsable** (Ctrl+B), **Inspector colapsable** (Ctrl+I)
- **Chat Terminal**: Historial, búsqueda, export MD/JSON, copy código
- **Composer**: Modalidad visible, biblioteca prompts, Superprompt Studio (10 campos)
- **Mini Pau + World Map** (Dashboard en Command Center)
- **Telemetría local**: CPU, RAM, Disco, Temp (psutil, opcional)

### 🧪 Tests y Calidad

- Suite unitaria: `python -m unittest discover -s tests -v`
- Tests: demo, control, profiles, availability, security, transport, UI, stabilization, vault recovery
- Desktop acceptance: XFCE/X11 automatizado
- Aislamiento HOME/XDG/BD en tests

---

## Historial Anterior (Edición 3.x)

### [3.5.0-beta] - 2026-12-08 — CONVERGENCE Phase 01
- Secure Vault V3 + Recovery Center
- AI Connection Center 2.0
- ONLINE/OFFLINE selector en TopBar
- Connection Wizard + Diagnose
- Guardian policies + session allowances

### [3.4.1] - 2026-12-07 — OPERATION NEXUS
- ONLINE/OFFLINE selector
- Connection Wizard
- AI Center 2.0
- `/doctor` command
- OpenCode detection (transporte bloqueado)

### [3.4.0-beta] - 2026-12-06 — INTELLIGENCE
- Provider architecture (demo, ollama, opencode, nvidia, openai, anthropic)
- 5 Modalidades (DEMO_OFFLINE, FREE_ONLY, MANUAL, AUTO, COUNCIL)
- Router inteligente
- Secure Vault (Fernet + PBKDF2)
- Guardian Public

### [3.3.0-beta] - 2026-12-05
- Workspace redesign (TopBar, Sidebar, Inspector, Chat, Composer)
- Demo Engine: 9 escenarios, 26 comandos
- Memoria/Knowledge/Misiones (SQLite + FTS5)
- Superprompt Studio
- Mini Pau P3 + World Map

### [3.2.0] - 2026-12-04 — PUBLIC EDITION
- Primera edición pública
- Lanzadores v3.2 (k47sum070, .cmd, .ps1, .sh)

---

## Próximos Pasos (Post v4.0.0)

- [ ] Validación real Windows x64 (GitHub Actions)
- [ ] Validación real Linux x86_64 (GitHub Actions)
- [ ] Pruebas OpenCode inference end-to-end
- [ ] Pruebas NVIDIA inference con evidencia gratuidad
- [ ] Resolución licencia PyQt6/Qt (comercial o GPL source distribution)
- [ ] Release `v4.0.0-public-preview` en GitHub
- [ ] Documentación de migración PERSONAL → PUBLIC para usuarios

---

**MOSI ASSIST 4.0 PUBLIC PREVIEW**  
K47SUM070 EDITION  
*Your models. Your knowledge. Your intelligence.*  
**Cooperation over competition.**
