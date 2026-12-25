"""Environment-based configuration for AI Live Support prototype.

All API keys and model endpoints are loaded strictly from environment variables
(or a local `.env` file excluded by `.gitignore`).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
KB_V1_DIR = DATA_DIR / "kb_v1"
REPORTS_DIR = PROJECT_ROOT / "reports"
CACHE_DIR = PROJECT_ROOT / ".cache"
HF_CACHE_DIR = CACHE_DIR / "huggingface"
FASTEMBED_CACHE_DIR = CACHE_DIR / "fastembed"
DEFAULT_LOCAL_EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"


def configure_local_cache() -> Path:
    """Default HuggingFace & FastEmbed caches to project `.cache/` when unset.

    Prevents `PermissionError: [WinError 5] Access is denied` on locked-down
    Windows profiles where `C:\\Users\\<user>\\.cache` is not writable.
    """
    HF_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    hub_dir = HF_CACHE_DIR / "hub"
    hub_dir.mkdir(parents=True, exist_ok=True)
    FASTEMBED_CACHE_DIR.mkdir(parents=True, exist_ok=True)

    os.environ.setdefault("HF_HOME", str(HF_CACHE_DIR))
    os.environ.setdefault("HF_HUB_CACHE", str(hub_dir))
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
    return HF_CACHE_DIR


@dataclass(frozen=True)
class VLLMConfig:
    base_url: str
    api_key: str
    chat_model: str
    embedding_model: str
    timeout_seconds: int = 60
    max_retries: int = 3
    embedding_batch_size: int = 16

    def validate_for_embedding(self) -> None:
        missing = []
        if not self.base_url:
            missing.append("VLLM_BASE_URL")
        if not self.api_key:
            missing.append("VLLM_API_KEY")
        if not self.embedding_model:
            missing.append("VLLM_EMBEDDING_MODEL")
        if missing:
            raise ValueError(
                "Missing V-LLM embedding configuration in environment/.env: "
                + ", ".join(missing)
                + ". Copy `.env.example` to `.env` and fill in the values from your mentor."
            )

    def validate_for_chat(self) -> None:
        missing = []
        if not self.base_url:
            missing.append("VLLM_BASE_URL")
        if not self.api_key:
            missing.append("VLLM_API_KEY")
        if not self.chat_model:
            missing.append("VLLM_CHAT_MODEL")
        if missing:
            raise ValueError(
                "Missing V-LLM chat configuration in environment/.env: "
                + ", ".join(missing)
                + ". Copy `.env.example` to `.env` and fill in the values from your mentor."
            )

    def safe_metadata(self) -> dict:
        """Return non-secret config metadata for experiment logging."""
        return {
            "provider": "V-LLM (Vingroup)",
            "base_url_configured": bool(self.base_url),
            "chat_model": self.chat_model or "<unset>",
            "embedding_model": self.embedding_model or "<unset>",
            "timeout_seconds": self.timeout_seconds,
            "max_retries": self.max_retries,
            "embedding_batch_size": self.embedding_batch_size,
        }


def load_vllm_config(env_file: Path | None = None) -> VLLMConfig:
    """Load V-LLM configuration from environment variables and optional `.env`."""
    dotenv_path = env_file or (PROJECT_ROOT / ".env")
    if dotenv_path.exists():
        load_dotenv(dotenv_path=dotenv_path, override=False)

    return VLLMConfig(
        base_url=os.getenv("VLLM_BASE_URL", "").strip(),
        api_key=os.getenv("VLLM_API_KEY", "").strip(),
        chat_model=os.getenv("VLLM_CHAT_MODEL", "").strip(),
        embedding_model=os.getenv("VLLM_EMBEDDING_MODEL", "").strip(),
        timeout_seconds=int(os.getenv("VLLM_TIMEOUT_SECONDS", "60")),
        max_retries=int(os.getenv("VLLM_MAX_RETRIES", "3")),
        embedding_batch_size=int(os.getenv("VLLM_EMBEDDING_BATCH_SIZE", "16")),
    )
