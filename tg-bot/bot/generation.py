"""Флаги отмены долгого запроса к API."""

_cancelled: set[int] = set()


def begin(user_id: int) -> None:
    _cancelled.discard(user_id)


def cancel(user_id: int) -> None:
    _cancelled.add(user_id)


def is_cancelled(user_id: int) -> bool:
    return user_id in _cancelled
