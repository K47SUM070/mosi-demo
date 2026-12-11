# MOSI ASSIST 4.0.1 PUBLIC RED GENESIS
**OPERATION: RED GENESIS** — K47SUM070 EDITION

## Estado de esta versión

Los paquetes 4.0.1 solo se adjuntan después de superar la suite nativa y las
pruebas del paquete extraído en Linux o Windows, según corresponda.
Consultar las notas de cada release y los archivos `VALIDATION-*.json`.
La versión anterior 4.0 se conserva; las instrucciones de descarga siguientes
se refieren a esos paquetes anteriores hasta que exista el nuevo prerelease.

Matrix RED, Mini Pau Live, costas y micropuntos del mapa con nodo simbólico
Argentina. Recursos originales Mini Pau conservados.
PC INFO es local: las capturas pueden mostrar hostname, IP y MAC; no compartirlas
sin revisión. Datos ausentes: **N/D**, nunca valores inventados.
Sin sensor térmico se usa animación conservadora de 4 FPS; a 72 °C se pausa.
La validación automatizada no reemplaza pruebas manuales de escritorio ni de
sensores físicos en cada PC. No se requiere Wine.

**Offline = respuestas simuladas del catálogo local, no IA generativa.**

[Español](LEEME.md) · [Comandos](COMANDOS.md) · [Seguridad](SECURITY.md) · [Privacidad](PRIVACY.md) · [Licencia](LICENSE)

---

## DESCARGA RÁPIDA

### Windows x64 (Portable)
1. Descarga **MOSI-4.0-Windows-x64.zip** desde [GitHub Releases](https://github.com/K47SUM070/mosi-demo/releases)
2. Descomprime en cualquier carpeta (ej. `C:\MOSI-DEMO`)
3. Ejecuta `MOSI-DEMO.cmd` o `MOSI-DEMO.ps1`
4. ¡Listo! No requiere instalación de Python

### Linux x86_64 (Portable)
1. Descarga **MOSI-4.0-Linux-x64.tar.gz** desde [GitHub Releases](https://github.com/K47SUM070/mosi-demo/releases)
2. Descomprime: `tar -xzf MOSI-4.0-Linux-x64.tar.gz`
3. Ejecuta: `./run-linux.sh`
4. ¡Listo! Incluye todas las dependencias Qt6

---

## VERIFICACIÓN DE INTEGRIDAD

Verifica la descarga con SHA256:
```bash
# Windows (PowerShell)
Get-FileHash MOSI-4.0-Windows-x64.zip -Algorithm SHA256

# Linux/macOS
sha256sum MOSI-4.0-Linux-x64.tar.gz
```
Compara con el archivo `SHA256SUMS.txt` incluido en la release.

---

## QUÉ ES MOSI ASSIST

MOSI ASSIST es un asistente de IA **local-first**, multiplataforma y enfocado en **privacidad**:

- **100% Offline por defecto** — Motor demostrativo local sin conexión a red
- **IA opcional** — NVIDIA NIM (con tu API Key) · OpenCode (solo descubrimiento de modelos)
- **Sin telemetría obligatoria** — Tú controlas qué sale de tu máquina
- **Vault de sesión** — Credenciales solo en memoria (RAM) durante la sesión
- **Guardian** — Autorización explícita **antes** de cada acción externa
- **Memoria/Conocimiento/Misiones** — SQLite local con FTS5, sin nube

> **IMPORTANTE**: El motor demostrativo (DEMO OFFLINE) **NO es una IA generativa real**. Es un simulador local con 9 escenarios guiados y respuestas contextuales predefinidas. Para IA real, configura NVIDIA NIM con tu API Key.

---

## CARACTERÍSTICAS PRINCIPALES

| Módulo | Descripción |
|--------|-------------|
| **Chat Terminal** | Interfaz tipo terminal con historial, búsqueda, exportación |
| **Modos Visuales** | Classic / Workspace / Command Center (Ctrl+1/2/3) |
| **Motor Demo Offline** | 9 escenarios guiados, 26 comandos, respuestas contextuales |
| **AI Connection Center** | Gestión de proveedores, modalidades, catálogos |
| **Secure Vault (Sesión)** | API Keys solo en memoria (RAM) durante la sesión |
| **Guardian Public** | Autorización por capacidad, alcance, riesgo, expiración |
| **Memoria** | Notas con categorías, tags, búsqueda full-text (FTS5) |
| **Knowledge Engine** | Importar documentos (MD/TXT/JSON/LOG), búsqueda textual |
| **Misiones** | CRUD completo, tareas, avances, exportación Markdown/JSON |
| **Superprompt Studio** | Editor estructurado 10 campos, plantillas persistentes |
| **Control Center** | Consola de comandos interna (F12) |

---

## PROVEEDORES DE IA SOPORTADOS

| Proveedor | Estado | Qué funciona | Requiere |
|-----------|--------|--------------|----------|
| **DEMO OFFLINE** | ✅ Funcional | Motor local completo (9 escenarios, 26 comandos) | Nada |
| **OpenCode** | 🔍 Solo descubrimiento | Listar modelos (13 free verificados) | CLI `opencode` instalado aparte |
| **NVIDIA NIM** | ✅ Inferencia | Chat con modelos NVIDIA (tu API Key) | API Key propia en Vault de sesión |
| OpenAI / Anthropic / Ollama | 🔒 Solo detección | No implementado | — |

### OpenCode — Solo Descubrimiento (Inference DESHABILITADA)
```
Modelos gratuitos verificados (13):
opencode/big-pickle
opencode/deepseek-v4.1-flash-free   ← Candidato de prueba
opencode/flint-40b-free
opencode/hy4-flash-free
opencode/iceman-free
opencode/mimo-v2.6-flash-free
opencode/muse-ember-1.1-free
opencode/nemotron-3.5-lightning-free
opencode/nemotron-3.5-super-vl-free
opencode/seaglass-alpha-free
opencode/subq-savant-1.4-free
opencode/tidepool-alpha-free
opencode/tinsel-alpha-free
```

> **⚠ LIMITACIÓN**: En PUBLIC PREVIEW 4.0, la **inferencia (chat) con OpenCode está DESHABILITADA**. El aislamiento `--standalone` **no ha sido verificado independientemente**. Solo funciona el **descubrimiento de modelos** (`opencode --standalone models`).
> 
> **Requisito**: Debes tener `opencode` instalado en tu sistema (`opencode --version` → v2.3.2+).
> 
> Para IA real usa: **DEMO OFFLINE** (local) o **NVIDIA NIM** (con tu API Key).

### NVIDIA NIM — Inferencia Completa (Tu API Key)
- Catálogo oficial: 33+ modelos en `https://integrate.api.nvidia.com/v1/models`
- **FREE ONLY**: Solo modelos con evidencia verificable de gratuidad vigente
- **MANUAL**: Modelos sin confirmar precio (bajo tu responsabilidad)
- Límites locales: 256 KB entrada, 4096 tokens salida

---

## MODALIDADES DE OPERACIÓN

| Modalidad | Comportamiento | Red | Guardian |
|-----------|----------------|-----|----------|
| **DEMO_OFFLINE** (default) | Solo motor local | ❌ Nunca | ❌ No requerido |
| **MANUAL** | Tú eliges proveedor/modelo | ✅ Bajo demanda | ✅ Por operación |
| **FREE_ONLY** | Solo modelos free verificados | ✅ Bajo demanda | ✅ Por operación |
| **AUTO** | ❌ Deshabilitado | — | — |
| **COUNCIL** | ❌ Deshabilitado | — | — |

---

## PRIMER INICIO

1. **Lanza MOSI** — Verás el *Cinematic Boot* (7 seg, configurable con `--intro 0`)
2. **Modo por defecto**: DEMO OFFLINE — Prueba `/ayuda` o `/escenario programación`
3. **Para IA real (NVIDIA)**: Ve a **MODELOS IA** (Ctrl+2 o sidebar) → Configura NVIDIA
4. **OpenCode**: Solo descubrimiento — Click **DESCUBRIR** → Verás 13 modelos free

---

## ALMACENAMIENTO DE DATOS

| Plataforma | Directorio |
|------------|------------|
| Linux | `~/.local/share/mosi-public-demo/` |
| Windows | `%LOCALAPPDATA%\mosi-public-demo\` |

Contiene:
- `mosi_public_demo.db` — SQLite (memoria, conocimiento, misiones, chats opt-in)
- `guardian_audit.db` — Registro de autorizaciones (solo metadatos)
- `settings.ini` — QSettings (preferencias UI)

**Sin `vault.enc` (vault persistente deshabilitado). Sin datos personales del desarrollador. Sin claves reales.**

---

## REQUISITOS MÍNIMOS

| Componente | Windows | Linux |
|------------|---------|-------|
| OS | Windows 10/11 x64 | Ubuntu 20.04+, Debian 11+, Fedora 35+, Arch |
| RAM | 2 GB | 2 GB |
| Disco | 500 MB | 500 MB |
| GPU | Cualquier (software rasterizer) | Mesa / NVIDIA / AMD |
| Red | Opcional (solo para IA externa) | Opcional |
| **OpenCode (opcional)** | Instalar desde opencode.ai | Instalar desde opencode.ai |

---

## COMPILACIÓN DESDE FUENTE

```bash
# Clonar
git clone https://github.com/K47SUM070/mosi-demo.git
cd mosi-demo

# Entorno virtual (recomendado)
python3 -m venv .venv
source .venv/bin/activate  # Linux
.venv\Scripts\activate     # Windows

# Dependencias
pip install -r requirements.txt

# Ejecutar
python run_demo_v2.py --mode workspace --intro 2

# Tests
python -m unittest discover -s tests -v
```

### Compilar ejecutable (PyInstaller)
```bash
pip install pyinstaller==6.10.0
python -m PyInstaller --clean MOSI-DEMO.spec
# Ejecutable en ./dist/k47sum070(.exe)
```

---

## ESTRUCTURA DEL PROYECTO

```
mosi-demo/
├── run_demo_v2.py          # Punto de entrada principal
├── MOSI-DEMO.spec          # Configuración PyInstaller
├── requirements.txt        # PyQt6, aiohttp, psutil, cryptography
├── providers/              # Proveedores de IA (demo, opencode, nvidia, ...)
├── mosi_control/           # Control Center (comandos internos)
├── mosi_data/              # Base de datos SQLite + FTS5
├── mosi_security/          # Vault (sesión) + Guardian
├── mosi_perf/              # Métricas de rendimiento
├── platforms/              # Métricas multiplataforma (psutil)
├── ui3/                    # Interfaz PyQt6 (widgets, paneles, temas)
├── demo_data/              # Motor demostrativo offline
├── docs/                   # Documentación técnica y evidencias
├── tests/                  # Suite de pruebas unitarias e integración
├── .github/workflows/      # CI/CD: build-release.yml
└── LEEME.md, COMANDOS.md, SECURITY.md, PRIVACY.md, CHANGELOG.md, LICENSE
```

---

## ENLACES

- **Repositorio**: https://github.com/K47SUM070/mosi-demo
- **Releases**: https://github.com/K47SUM070/mosi-demo/releases
- **Issues**: https://github.com/K47SUM070/mosi-demo/issues
- **Seguridad**: Ver [SECURITY.md](SECURITY.md) y [PRIVACY.md](PRIVACY.md)

---

## LICENCIA

Ver [LICENSE](LICENSE) y [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)

---

**MOSI ASSIST 4.0 PUBLIC PREVIEW**  
K47SUM070 EDITION  
*Your models. Your knowledge. Your intelligence.*  
**Cooperation over competition.**

### Icono K47SUM070
Windows: abrir `k47sum070.exe` desde el paquete extraído.
Linux: ejecutar `./run-linux.sh`; opcionalmente `./install-shortcut.sh` desde el paquete extraído para añadir un acceso al menú del usuario. No requiere sudo.
