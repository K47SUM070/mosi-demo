# MOSI ASSIST 4.0 — Technical Architecture (Public Edition)

## Overview

MOSI ASSIST 4.0 PUBLIC PREVIEW is a local-first, privacy-focused AI assistant built with Python 3.12+ and PyQt6. It operates offline by default with optional opt-in connections to external AI providers.

## Core Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      MOSI ASSIST 4.0                        │
├─────────────────────────────────────────────────────────────┤
│  UI Layer (PyQt6)                                           │
│  ├── TopBar (mode selector, connectivity, model selector)  │
│  ├── SidebarV2 (navigation, collapsible)                   │
│  ├── Center Stack (Chat, Memory, Knowledge, Missions,      │
│  │                AI Center, Vault, Guardian, Config)      │
│  ├── Inspector (contextual panels, telemetry)              │
│  └── Control Console (F12, internal commands)              │
├─────────────────────────────────────────────────────────────┤
│  Application Core                                           │
│  ├── ConversationController (request/response lifecycle)   │
│  ├── AIRouter (provider selection, modality enforcement)   │
│  ├── ProviderRegistry (provider lifecycle management)      │
│  └── DemoEngine (offline scenarios, 9 guided workflows)    │
├─────────────────────────────────────────────────────────────┤
│  Security Layer                                             │
│  ├── GuardianPublic (authorization, capabilities, audit)   │
│  ├── SecureVault (Fernet + PBKDF2, 600k iterations)        │
│  └── ExternalOperation (consent-gated I/O)                 │
├─────────────────────────────────────────────────────────────┤
│  Data Layer (SQLite + FTS5)                                 │
│  ├── Notes (Memory) — CRUD, categories, tags, full-text    │
│  ├── Documents (Knowledge) — import MD/TXT/JSON/LOG, FTS5  │
│  ├── Missions — tasks, progress, logs, export MD/JSON      │
│  ├── Conversation Turns (opt-in) — local archive           │
│  └── Authorization Events — Guardian audit (metadata only) │
├─────────────────────────────────────────────────────────────┤
│  Provider Layer                                             │
│  ├── DemoProvider (offline, always available)              │
│  ├── OpenCodeProvider (CLI --standalone, detection only)   │
│  ├── NVIDIAProvider (HTTP/SSE, OpenAI-compatible)          │
│  └── Stub providers (OpenAI, Anthropic, Ollama — detect)   │
└─────────────────────────────────────────────────────────────┘
```

## Modalities (Operation Modes)

| Modality | Behavior | Network | Guardian |
|----------|----------|---------|----------|
| `DEMO_OFFLINE` | Local demo engine only | ❌ Never | ❌ Not required |
| `MANUAL` | User selects provider/model | ✅ On request | ✅ Per operation |
| `FREE_ONLY` | Verified free models only | ✅ On request | ✅ Per operation |
| `AUTO` | **Disabled** — selection not validated | — | — |
| `COUNCIL` | **Disabled** — limits not validated | — | — |

## Provider Details

### DemoProvider (Always Active)
- **Transport**: In-process function calls
- **Models**: `demo-offline`, `demo-scenario`
- **Capabilities**: 9 guided scenarios, 26 commands, topic detection
- **Auth**: None required

### OpenCodeProvider (Detection Only)
- **Transport**: `opencode --standalone` CLI (JSON via stdin/stdout)
- **Isolation**: Private server, temp working dir, no tools/MCP
- **Models**: 102 detected, 13 verified free (`opencode/*-free`)
- **Status**: **Inference disabled** — transport isolation not independently verified
- **Auth**: None (local CLI)

### NVIDIAProvider (Manual Configuration)
- **Transport**: HTTPS + SSE to `https://integrate.api.nvidia.com/v1`
- **Auth**: User API Key in Secure Vault (Fernet encrypted)
- **Models**: 33+ from official catalog
- **FREE ONLY**: Requires verifiable cost evidence per model/account
- **Limits**: 256KB input, 4096 tokens output (application ceiling)

## Security Model

### Guardian Public
- **Capability-based authorization**: One-time, scoped, expiring
- **Risk levels**: LOW (discovery), MEDIUM (inference), HIGH (tools/files)
- **Audit log**: SQLite, metadata only (no payloads, no secrets)
- **Revocation**: Immediate, session-scoped

### Secure Vault
- **Algorithm**: Fernet (AES-128-CBC + HMAC-SHA256)
- **KDF**: PBKDF2-HMAC-SHA256, 600,000 iterations
- **Storage**: `vault.enc` (0600) in app data dir (0700)
- **Auto-lock**: 300s default, configurable
- **Keys**: Never in code, config, logs, or Git

### Data Isolation
- **Public edition data**: `~/.local/share/mosi-public-demo/` (Linux) / `%LOCALAPPDATA%\mosi-public-demo\` (Windows)
- **No shared paths** with PERSONAL edition
- **No credential migration** between editions

## Build & Distribution

### PyInstaller Specification
- Entry point: `run_demo_v2.py`
- Assets: `ui3/assets/` (icons, Mini Pau, world map)
- Console: Hidden (GUI mode)
- UPX: Disabled (compatibility)

### GitHub Actions Workflow
- **File**: `.github/workflows/build-release.yml`
- **Jobs**: `build-windows`, `build-linux` (parallel)
- **Release job**: Depends on both builds, manual trigger
- **Artifacts**: `MOSI-4.0-Windows-x64.zip`, `MOSI-4.0-Linux-x64.tar.gz`, `SHA256SUMS.txt`

## Licensing

- **Application code**: GPL-3.0-or-later (see LICENSE)
- **PyQt6**: GPL-3.0 with Qt-GPL-exception-1.0 **OR** Commercial Qt License
- **Qt6 runtime**: LGPL-3.0 / GPL-3.0 with exceptions
- **Dependencies**: Apache-2.0, BSD-3-Clause, MIT, PSF-2.0
- **Proprietary assets**: Mini Pau artwork, MOSI Symbol icons — **require written permission for redistribution**

See `THIRD_PARTY_NOTICES.md` for complete inventory.

## Version Information

- **Version**: 4.0
- **Release**: PUBLIC PREVIEW
- **Edition**: UNIVERSAL INTELLIGENCE
- **Author**: K47SUM070
- **Year**: 2026
- **Motto**: Cooperation over competition.