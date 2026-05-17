from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AppConfig:
    """应用运行配置。"""

    target_processes: tuple[str, ...] = (
        "dota2.exe",
        "cs2.exe",
        "valorant-win64-shipping.exe",
    )
    refresh_interval_ms: int = 30
    debug: bool = True
    max_candidates: int = 9
