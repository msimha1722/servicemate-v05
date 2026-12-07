"""Settings for ServiceMate. Every value can be overridden with an environment variable."""
import os
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Config:
    model: str
    ollama_host: str
    temperature: float
    seed: int
    num_ctx: int
    num_predict: int
    max_steps: int
    max_invalid_outputs: int
    max_blocked_repeats: int
    prompt_style: str
    retry_temperature: float
    compact_tools: bool
    db_path: Path
    log_path: Path

    def settings(self) -> dict:
        """Everything that changes behaviour, written to the log at the start of a run."""
        return {key: value for key, value in asdict(self).items()
                if key not in ("db_path", "log_path", "ollama_host")}


def load_config(**overrides) -> Config:
    env = os.environ.get
    values = {
        "model": env("SERVICEMATE_MODEL", "llama3.1:8b"),
        "ollama_host": env("OLLAMA_URL", "http://127.0.0.1:11434"),
        "temperature": float(env("SERVICEMATE_TEMPERATURE", "0.0")),
        "seed": int(env("SERVICEMATE_SEED", "42")),
        "num_ctx": int(env("SERVICEMATE_NUM_CTX", "8192")),
        "num_predict": int(env("SERVICEMATE_NUM_PREDICT", "512")),
        "max_steps": int(env("SERVICEMATE_MAX_STEPS", "6")),
        "max_invalid_outputs": 2,
        "max_blocked_repeats": 2,
        "prompt_style": env("SERVICEMATE_PROMPT", "v2"),
        "retry_temperature": float(env("SERVICEMATE_RETRY_TEMPERATURE", "0.3")),
        "compact_tools": env("SERVICEMATE_COMPACT_TOOLS", "0") == "1",
        "db_path": Path(env("SERVICEMATE_DB", str(ROOT / "data" / "servicemate.db"))),
        "log_path": Path(env("SERVICEMATE_LOG", str(ROOT / "logs" / "dev.jsonl"))),
    }
    values.update({key: value for key, value in overrides.items() if value is not None})
    return Config(**values)
