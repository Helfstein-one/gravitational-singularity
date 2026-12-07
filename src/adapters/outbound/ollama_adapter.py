"""
Outbound Adapter: Ollama HTTP API Adapter.
Implements ILLMClient using Python standard library urllib.
"""

from __future__ import annotations
import json
import os
import urllib.request
import urllib.error
from typing import Any
from src.ports.outbound.llm_client_port import ILLMClient
from src.domain.exceptions import ModelInferenceError


class OllamaClientAdapter(ILLMClient):
    """Concrete implementation of ILLMClient for local Ollama daemon."""

    # Core triad stays resident; secondary/heavy models use short keep_alive to protect 16GB RAM
    PINNED_MODELS = {"qwen2.5-coder:7b", "deepseek-r1:1.5b", "nomic-embed-text", "nomic-embed-text:latest"}

    def __init__(self, base_url: str = "http://127.0.0.1:11434"):
        self.base_url = base_url.rstrip("/")

    def _resolve_keep_alive(self, model: str) -> int | str:
        if model in self.PINNED_MODELS:
            return -1
        return "3m"

    def generate(
        self,
        prompt: str,
        model: str,
        system_prompt: str | None = None,
        temperature: float = 0.0,
        response_format: str | dict[str, Any] | None = None,
        grammar: str | None = None,
    ) -> str:
        keep_alive = self._resolve_keep_alive(model)
        num_ctx = int(os.environ.get("SINGULARITY_NUM_CTX", "8192"))
        # Zero cold-swap for core triad (-1), short TTL ("3m") for secondary/heavy models
        options: dict[str, Any] = {
            "temperature": temperature,
            "keep_alive": keep_alive,
            "num_ctx": num_ctx,
            "f16_kv": True,
        }
        if grammar:
            options["grammar"] = grammar

        if system_prompt:
            num_keep = max(32, int(len(system_prompt) / 3.8))
            options["num_keep"] = num_keep

        payload: dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "keep_alive": keep_alive,
            "options": options,
        }
        if system_prompt:
            payload["system"] = system_prompt
        if response_format:
            payload["format"] = response_format

        req = urllib.request.Request(
            f"{self.base_url}/api/generate",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data.get("response", "")
        except Exception as e:
            raise ModelInferenceError(f"Ollama generation failed for {model}: {e}") from e

    def embed(self, text: str, model: str = "nomic-embed-text") -> list[float]:
        payload = {"model": model, "prompt": text}
        req = urllib.request.Request(
            f"{self.base_url}/api/embeddings",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data.get("embedding", [])
        except Exception as e:
            raise ModelInferenceError(f"Ollama embedding failed for {model}: {e}") from e

    def list_models(self) -> list[dict[str, Any]]:
        try:
            req = urllib.request.Request(f"{self.base_url}/api/tags")
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                models = []
                for m in data.get("models", []):
                    name = m.get("name", "")
                    sz = round(m.get("size", 0) / (1024**3), 2)
                    role = "General"
                    if "coder" in name or "-c" in name:
                        role = "Builder / Coding"
                    elif "smollm" in name:
                        role = "Micro-Worker / Fast Coder"
                    elif "hermes" in name or "moe" in name:
                        role = "Agentic / Tool Calling"
                    elif "deepseek-r1" in name or "-r" in name:
                        role = "Skeptic / Reasoning"
                    elif "embed" in name:
                        role = "Scout / Semantic RAG"
                    models.append({"name": name, "size_gb": sz, "role": role})
                return models
        except Exception:
            return []

    def get_resident_vram(self) -> dict[str, float]:
        """Queries Ollama /api/ps to return actually resident models and VRAM in GB."""
        try:
            req = urllib.request.Request(f"{self.base_url}/api/ps")
            with urllib.request.urlopen(req, timeout=2) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return {
                    m.get("name", ""): round(m.get("size_vram", 0) / (1024**3), 2)
                    for m in data.get("models", [])
                    if m.get("name")
                }
        except Exception:
            return {}

    def lock_models_in_vram(self, models: list[str]) -> dict[str, bool]:
        """Locks model weights in Apple Silicon Metal VRAM with keep_alive: -1, preventing macOS paging."""
        results: dict[str, bool] = {}
        for m in models:
            payload = {
                "model": m,
                "prompt": "",
                "keep_alive": -1,
            }
            try:
                req = urllib.request.Request(
                    f"{self.base_url}/api/generate",
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"}
                )
                with urllib.request.urlopen(req, timeout=10) as resp:
                    results[m] = resp.status == 200
            except Exception:
                results[m] = False
        return results
