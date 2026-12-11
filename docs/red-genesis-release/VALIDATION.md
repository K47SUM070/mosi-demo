# RED GENESIS — criterios de entrega

- Rama pública basada en su main remoto, sin historial personal importado.
- Solo selección explícita de render/PC INFO; no bases, Vault, claves,
  conversaciones, logs, capturas personales ni respaldos.
- Pruebas de red/procesos bloqueadas por el arnés existente. CIM/lspci se
  sustituyen por fixtures en tests; la app permite solo consultas locales fijas.
- Compilación Linux ELF64 y Windows PE x64 en runners estándar públicos separados.
- Suite aislada nativa y pruebas del binario/lanzadores del archivo extraído:
  identidad pública, recursos originales, tres modalidades y PC INFO.
- Hash de cada paquete conservado desde el runner, no regenerado para esconder
  diferencias. Consolidar los dos manifiestos sin colisionar sus nombres.
- Actions de upstream verificadas por GitHub API, retención de artifacts 1 día.
  Sin servicio pago ni publicación con token de escritura en CI.
- Prerelease/borrador hasta aceptación manual. No afirmar validación física,
  persistencia entre reinicios, compatibilidad con todo Windows/Linux ni firma
  Authenticode. Linux requiere glibc 2.35 o posterior.
- Si Windows falla, no adjuntar un binario nuevo ni cambiar el último funcional.
- Dependencias de entrega en `requirements-release.txt`: Qt 6.11.2/PyQt 6.11.0.
  La primera ejecución con Qt 6.12.1 se interrumpió en navegación en ambos
  sistemas. El segundo intento localizó referencias QVariant a etiquetas ya
  eliminadas al refrescar PC INFO; no era suficiente fijar Qt. Se reemplazan
  por referencias Python con ciclo de vida explícito y se prueba el refresco
  después de procesar las eliminaciones diferidas. No se omite ninguna prueba.

## Reversión

No se modifica main ni se reemplazan tags/releases anteriores. Volver al paquete
4.0 anterior no requiere recuperar datos de otra edición; no borrar datos locales.
