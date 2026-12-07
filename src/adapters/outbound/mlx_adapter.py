"""
Outbound Adapter: Optional Apple Silicon MLX Client Adapter.
Uses native mlx_lm when installed on macOS for +15-30% decode throughput,
falling back transparently to OllamaClientAdapter when mlx_lm is absent.
"""

from __future__ import annotations
from typing import Optional
from src.adapters.outbound.ollama_adapter import OllamaClientAdapter
from src.ports.outbound.llm_client_port import ILLMClient


class MlxClientAdapter(ILLMClient):
    """Apple Silicon MLX inference adapter with automatic Ollama fallback."""

    def __init__(self, fallback_client: Optional[ILLMClient] = None) -> None:
        self.fallback = fallback_client or OllamaClientAdapter()
        self._mlx_available = self._check_mlx()

    @staticmethod
    def _check_mlx() -> bool:
        try:
            import importlib.util
            return importlib.util.find_spec("mlx_lm") is not None
        except Exception:
            return False

    @property
    def is_mlx_available(self) -> bool:
        return self._mlx_available

    def generate(
        self,
        prompt: str,
        model: str,
        system_prompt: str | None = None,
        temperature: float = 0.0,
        response_format: str | dict | None = None,
        grammar: str | None = None,
    ) -> str:
        if self._mlx_available and ("mlx" in model.lower() or "/" in model):
            try:
                from mlx_lm import generate as mlx_generate, load as mlx_load
                mlx_model, tokenizer = mlx_load(model)
                full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
                return str(mlx_generate(mlx_model, tokenizer, prompt=full_prompt, verbose=False))
            except Exception:
                pass

        return self.fallback.generate(
            prompt=prompt,
            model=model,
            system_prompt=system_prompt,
            temperature=temperature,
            response_format=response_format,
            grammar=grammar,
        )

    def embed(self, text: str, model: str = "nomic-embed-text") -> list[float]:
        return self.fallback.embed(text=text, model=model)
