"""OpenCode v2.3.2 integration — official CLI with --standalone mode.

Uses opencode CLI with --standalone flag for model discovery.
Inference is DISABLED in PUBLIC PREVIEW: --standalone isolation not independently verified.
No shared background service, no private file access.
"""
from __future__ import annotations

import asyncio
import json
import shutil
import tempfile
from dataclasses import replace
from typing import AsyncIterator, Optional

from providers.base import AIProvider, ProviderConfig, ProviderStatus, Message, CompletionResponse
from providers.nvidia_provider import ProviderError
from mosi_security.external import require_consent


class OpenCodeProvider(AIProvider):
    """OpenCode integration using official CLI with --standalone mode.
    
    Current status (PUBLIC PREVIEW 4.0):
    - Model discovery: ENABLED via `opencode --standalone models`
    - Inference (completion): DISABLED — transport isolation not independently verified
    - --standalone mode provides: private server, temp working dir, no tools/MCP
    - However, independent verification of complete sandbox properties is pending
    - Use DEMO OFFLINE or NVIDIA (with your API key) for actual inference
    """
    provider_type = "opencode"
    display_name = "OpenCode (Discovery Only)"
    
    # Known free models from the opencode provider (verified via opencode models output)
    KNOWN_FREE_MODELS = frozenset({
        "opencode/big-pickle",
        "opencode/deepseek-v4.1-flash-free",
        "opencode/flint-40b-free",
        "opencode/hy4-flash-free",
        "opencode/iceman-free",
        "opencode/mimo-v2.6-flash-free",
        "opencode/muse-ember-1.1-free",
        "opencode/nemotron-3.5-lightning-free",
        "opencode/nemotron-3.5-super-vl-free",
        "opencode/seaglass-alpha-free",
        "opencode/subq-savant-1.4-free",
        "opencode/tidepool-alpha-free",
        "opencode/tinsel-alpha-free",
    })
    
    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self.config.api_key = ""  # Never stored in config
        self.config.is_free = False  # Default; free models determined at discovery
        self.config.is_local = True
        self.config.known_limits = {
            "note": "OpenCode local integration. Model discovery available. Inference disabled pending verified isolation. Free models listed via opencode provider."
        }
        self._models_cache: list[dict] = []
        self._version = ""
    
    @property
    def supported_models(self) -> list[str]:
        return [m["id"] for m in self._models_cache]
    
    def operation(self, action: str, messages=(), model=None, modality="manual", 
                  max_tokens=1024, stream=True, request_id="") -> 'ExternalOperation':
        from mosi_security.external import ExternalOperation
        import json
        payload = ""
        if action == "completion":
            payload = json.dumps({
                "model": model or self.config.model,
                "messages": [{"role": m.role, "content": m.content} for m in messages],
                "max_tokens": max_tokens, "stream": stream,
            }, sort_keys=True, ensure_ascii=False)
        return ExternalOperation(
            self.config.id, self.provider_type, model or self.config.model,
            "opencode:cli/--standalone",
            action, payload, modality, 
            "free" if self._is_model_free(model or self.config.model) else "unknown",
            max_tokens if action == "completion" else 0,
            request_id=request_id,
        )
    
    def _is_model_free(self, model_id: str) -> bool:
        """Check if model is from the free opencode provider."""
        if not model_id:
            return False
        return model_id in self.KNOWN_FREE_MODELS
    
    def _opencode_cmd(self, subcommand: str, args: list[str] = None) -> list[str]:
        """Build opencode command with --standalone flag."""
        cmd = ["opencode", "--standalone", subcommand]
        if args:
            cmd.extend(args)
        return cmd
    
    async def _run_cmd(self, cmd: list[str], input_data: Optional[str] = None) -> tuple[int, str, str]:
        """Run a command and return (returncode, stdout, stderr)."""
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=asyncio.subprocess.PIPE if input_data else asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(
                process.communicate(input_data.encode() if input_data else None),
                timeout=120
            )
            return process.returncode, stdout.decode("utf-8", errors="ignore"), stderr.decode("utf-8", errors="ignore")
        except asyncio.TimeoutError:
            process.kill()
            await process.wait()
            raise ProviderError("timeout", "Comando OpenCode excedió el tiempo límite")
    
    async def connect(self, authorization=None, modality="manual", request_id="", **kwargs) -> bool:
        """Discover models via OpenCode CLI."""
        op = self.operation("discovery", modality=modality, request_id=request_id)
        require_consent(authorization, op)
        
        try:
            cmd = ["opencode", "--standalone", "models"]
            returncode, stdout, stderr = await self._run_cmd(cmd)
            if returncode != 0:
                raise ProviderError("cli_error", f"opencode models falló: {stderr[:500]}")
            
            # Parse models - OpenCode returns plain text lines
            models = []
            for line in stdout.strip().splitlines():
                line = line.strip()
                if not line:
                    continue
                model_id = line.strip()
                provider = "opencode" if model_id.startswith("opencode/") else model_id.split("/")[0]
                is_free = self._is_model_free(model_id)
                models.append({
                    "id": model_id,
                    "name": model_id,
                    "provider": provider,
                    "cost_status": "free" if is_free else ("unknown" if provider == "opencode" else "paid"),
                    "description": f"{provider} model via OpenCode (discovery only)",
                })
            
            self._models_cache = models
            self.set_status(ProviderStatus.CONNECTED)
            return True
        except ProviderError:
            raise
        except Exception as e:
            raise ProviderError("connection", f"Error conectando a OpenCode: {e}") from e
    
    async def disconnect(self):
        self.set_status(ProviderStatus.DISCONNECTED)
    
    def get_models(self) -> list[dict]:
        return [m.copy() for m in self._models_cache]
    
    def validate_completion(self, messages: list[Message], model: str, max_tokens: int):
        if model not in self.supported_models:
            raise ProviderError("model", "Seleccione un modelo del catálogo OpenCode autorizado")
        if not 1 <= max_tokens <= 32768:
            raise ProviderError("limit", "Límite de salida: 1–32768 tokens")
        if any(m.role not in ("system", "user", "assistant") or not isinstance(m.content, str) for m in messages):
            raise ProviderError("message", "Solo chat textual; herramientas no autorizadas")
    
    async def complete(
        self,
        messages: list[Message],
        model: Optional[str] = None,
        max_tokens: int = 4096,
        stream: bool = False,
        authorization=None,
        modality: str = "manual",
        request_id: str = "",
        **kwargs
    ) -> CompletionResponse | AsyncIterator[CompletionResponse]:
        """Inference DISABLED in PUBLIC PREVIEW.
        
        OpenCode --standalone transport isolation has not been independently verified.
        Model discovery is available; inference requires explicit opt-in after verification.
        """
        raise ProviderError(
            "inference_disabled",
            "OpenCode inference disabled in PUBLIC PREVIEW: --standalone isolation not independently verified. "
            "Model discovery available. Use DEMO OFFLINE or configure NVIDIA with your API key for inference."
        )
    
    async def test_connection(self, **kwargs) -> tuple[bool, str]:
        try:
            await self.connect(**kwargs)
            return True, f"OpenCode conectado (discovery only); {len(self._models_cache)} modelos disponibles"
        except Exception as e:
            return False, str(e)
    
    def get_status(self) -> dict:
        status = super().get_status()
        status.update({
            "models_count": len(self._models_cache),
            "free_models_count": sum(1 for m in self._models_cache if m["cost_status"] == "free"),
            "inference_enabled": False,
            "note": "Discovery only; inference disabled pending verified isolation",
        })
        return status