from gameime.core.single_instance import ERROR_ALREADY_EXISTS, SingleInstanceGuard


class FakeKernelApi:
    def __init__(self, *, handle: int, last_error: int) -> None:
        self.handle = handle
        self.last_error = last_error
        self.closed: list[int] = []
        self.released: list[int] = []

    def create_mutex(self, name: str) -> int | None:
        return self.handle

    def get_last_error(self) -> int:
        return self.last_error

    def release_mutex(self, handle: int) -> None:
        self.released.append(handle)

    def close_handle(self, handle: int) -> None:
        self.closed.append(handle)


def test_single_instance_guard_acquires_new_mutex() -> None:
    fake = FakeKernelApi(handle=100, last_error=0)

    with SingleInstanceGuard("Local\\GameIME.Tests", fake) as guard:
        assert guard.acquired is True

    assert fake.released == [100]
    assert fake.closed == [100]


def test_single_instance_guard_rejects_existing_mutex() -> None:
    fake = FakeKernelApi(handle=100, last_error=ERROR_ALREADY_EXISTS)

    with SingleInstanceGuard("Local\\GameIME.Tests", fake) as guard:
        assert guard.acquired is False

    assert fake.released == []
    assert fake.closed == [100]
