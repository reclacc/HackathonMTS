"""In-memory хранилище последнего маршрута пользователя (пока нет GET /track)."""

from bot.schemas import TrackResponse

_tracks: dict[int, TrackResponse] = {}


def save_track(user_id: int, track: TrackResponse) -> None:
    _tracks[user_id] = track


def get_track(user_id: int) -> TrackResponse | None:
    return _tracks.get(user_id)
