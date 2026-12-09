# THIRD PARTY NOTICES — MOSI ASSIST 4.0 PUBLIC PREVIEW

Este documento enumera los componentes de terceros incluidos en MOSI ASSIST 4.0 PUBLIC PREVIEW, sus licencias y avisos de copyright correspondientes.

---

## RUNTIME INCLUIDO EN BINARIOS (PyInstaller)

### Python 3.12.x
- **Licencia**: PSF License Agreement 2.0
- **Copyright**: © 2001-2026 Python Software Foundation
- **Fuente**: https://www.python.org/download/releases/3.12.0/license/
- **Nota**: Incluido completo en el ejecutable (biblioteca estándar + binario)

### PyInstaller Bootloader
- **Licencia**: GPL-3.0-or-later WITH Bootloader-exception
- **Copyright**: © 2010-2026 PyInstaller Development Team
- **Fuente**: https://github.com/pyinstaller/pyinstaller/blob/main/bootloader/LICENSE
- **Excepción**: Permite distribución de aplicaciones sin requerir que la aplicación sea GPL

---

## DEPENDENCIAS PYTHON (requirements.txt)

### PyQt6 ≥6.4,<7
- **Licencia**: GPL-3.0-only WITH Qt-GPL-exception-1.0 **O** Licencia Comercial Qt
- **Copyright**: © 2021-2026 The Qt Company Ltd / Riverbank Computing
- **Fuente**: https://www.riverbankcomputing.com/software/pyqt/license
- **Aviso Crítico**: 
  - PyQt6 se distribuye bajo **GPL-3.0 con excepción** o licencia comercial
  - Para distribuir binarios con PyQt6, DEBES:
    - Opción A: Adquirir licencia comercial de The Qt Company
    - Opción B: Cumplir GPL-3.0: distribuir código fuente completo, permitir relink, incluir avisos
  - Qt6 (libqt6core6t64, etc.) usa LGPL-3.0 / GPL-3.0 con excepciones por archivo
  - Verificar plugins de plataforma, fuentes, y avisos efectivamente incluidos en el binario

### aiohttp ≥3.9,<4
- **Licencia**: Apache-2.0
- **Copyright**: © 2013-2026 aiohttp contributors
- **Fuente**: https://github.com/aio-libs/aiohttp/blob/master/LICENSE.txt

### psutil ≥5.9,<8
- **Licencia**: BSD-3-Clause
- **Copyright**: © 2009-2026 Giampaolo Rodola' and contributors
- **Fuente**: https://github.com/giampaolo/psutil/blob/master/LICENSE

### cryptography ≥41,<50
- **Licencia**: Apache-2.0 OR BSD-3-Clause
- **Copyright**: © 2013-2026 cryptography developers
- **Fuente**: https://github.com/pyca/cryptography/blob/main/LICENSE

---

## DEPENDENCIAS DEL SISTEMA (Linux Build)

### Qt6 Libraries (Ubuntu 22.04: libqt6core6t64, libqt6widgets6, libqt6gui6, libqt6network6, libqt6dbus6, libqt6svg6)
- **Licencia**: LGPL-3.0 / GPL-3.0 WITH Qt-LGPL-exception-1.1
- **Copyright**: © 2021-2026 The Qt Company Ltd
- **Fuente**: https://www.qt.io/licensing
- **Nota**: Enlazadas dinámicamente en el sistema destino. El binario PyInstaller incluye solo las librerías Python; Qt6 se resuelve en runtime via librerías del sistema.

### OpenSSL 3 (libssl3, libcrypto3)
- **Licencia**: Apache-2.0
- **Copyright**: © 1998-2026 The OpenSSL Project
- **Fuente**: https://www.openssl.org/source/license.html

### Mesa / OpenGL (libgl1-mesa-glx, libegl1, libopengl0)
- **Licencia**: MIT
- **Copyright**: © 1999-2026 Mesa Contributors

### XCB / X11 Libraries (libxcb-*, libxkbcommon*, libfontconfig1, libfreetype6, libharfbuzz0b)
- **Licencias**: Varias (MIT, BSD, HPND)
- **Copyright**: Respectivos autores

---

## ASSETS GRÁFICOS INCLUIDOS

### Mini Pau (ui3/assets/mini_pau_master.png, mini_pau_portrait.png)
- **Licencia**: Propietaria — **Requiere autorización expresa del titular (K47SUM070) para redistribución**
- **Copyright**: © 2026 K47SUM070
- **Nota**: NO se incluye en licencias abiertas. Para distribución binaria, contactar al titular.

### MOSI Symbol Icons (ui3/assets/mosi_symbol_*.png)
- **Licencia**: Propietaria — **Requiere autorización expresa del titular (K47SUM070) para redistribución**
- **Copyright**: © 2026 K47SUM070

### World Map Coastlines (ui3/assets/world_coasts.py)
- **Origen**: Datos de costa simplificados de dominio público / Natural Earth
- **Licencia**: Dominio público / CC0
- **Fuente**: https://www.naturalearthdata.com/

---

## HERRAMIENTAS DE DESARROLLO (No incluidas en binarios)

### Git
- **Licencia**: GPL-2.0
- **Copyright**: © 2005-2026 Junio C Hamano et al.

### GitHub Actions / Actions Tools
- **checkout@v4**: MIT
- **setup-python@v5**: MIT
- **upload-artifact@v4**: MIT
- **softprops/action-gh-release@v1**: MIT

### PyInstaller (Build Tool)
- **Licencia**: GPL-3.0-or-later WITH Bootloader-exception
- **Copyright**: © 2010-2026 PyInstaller Development Team

### unittest / pytest (Testing)
- **unittest**: PSF-2.0 (stdlib)
- **pytest**: MIT

---

## RESUMEN DE OBLIGACIONES PARA DISTRIBUCIÓN BINARIA

| Componente | Licencia | Acción Requerida |
|------------|----------|------------------|
| Python | PSF-2.0 | Incluir aviso de licencia |
| PyInstaller Bootloader | GPL-3.0 + excepción | Incluir aviso, excepción cubre app |
| **PyQt6** | **GPL-3.0 + excepción O Comercial** | **CRÍTICO: Resolver vía GPL (código fuente) O licencia comercial Qt** |
| Qt6 (runtime) | LGPL-3.0 / GPL-3.0 + excepción | Enlace dinámico OK; permitir relink; incluir avisos |
| aiohttp | Apache-2.0 | Incluir LICENSE, NOTICE |
| psutil | BSD-3-Clause | Incluir aviso copyright |
| cryptography | Apache-2.0 / BSD | Incluir aviso |
| Mini Pau / MOSI Symbol | Propietaria | **Autorización escrita K47SUM070 requerida** |

---

## ARCHIVOS DE LICENCIA INCLUIDOS EN PAQUETES

Cada release incluye en el ZIP/TAR.GZ:
- `LICENSE` — Licencia del proyecto MOSI
- `THIRD_PARTY_NOTICES.md` — Este archivo
- `README.md` / `LEEME.md` — Con referencias a licencias

---

## CONTACTO PARA LICENCIAS

Para consultas sobre licencias de assets propietarios (Mini Pau, MOSI Symbol) o resolución GPL/Comercial de Qt/PyQt6:
- **Titular**: K47SUM070

---

**MOSI ASSIST 4.0 PUBLIC PREVIEW**  
*Your models. Your knowledge. Your intelligence.*  
**Cooperation over competition.**