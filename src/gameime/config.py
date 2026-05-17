from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppConfig:
    """应用运行配置。"""

    target_processes: tuple[str, ...] = (
        "dota2.exe",
        "cs2.exe",
        "valorant-win64-shipping.exe",
    )
    refresh_interval_ms: int = 30
    input_open_delay_ms: int = 120
    focus_lost_check_delay_ms: int = 50
    debug: bool = True
    max_candidates: int = 9
    log_file: Path = Path.home() / "gameime.log"
