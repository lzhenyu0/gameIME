from __future__ import annotations

from typing import Protocol

from gameime.win32 import kernel32

ERROR_ALREADY_EXISTS = 183


class KernelApi(Protocol):
    def create_mutex(self, name: str) -> int | None: ...

    def get_last_error(self) -> int: ...

    def release_mutex(self, handle: int) -> None: ...

    def close_handle(self, handle: int) -> None: ...


class SingleInstanceGuard:
    """用命名 mutex 防止重复启动。"""

    def __init__(self, name: str, kernel_api: KernelApi = kernel32) -> None:
        self._name = name
        self._kernel = kernel_api
        self._handle: int | None = None
        self.acquired = False

    def __enter__(self) -> SingleInstanceGuard:
        self._handle = self._kernel.create_mutex(self._name)
        self.acquired = bool(self._handle) and self._kernel.get_last_error() != ERROR_ALREADY_EXISTS
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:  # noqa: ANN001
        if self._handle is None:
            return
        if self.acquired:
            self._kernel.release_mutex(self._handle)
        self._kernel.close_handle(self._handle)
        self._handle = None
        self.acquired = False
