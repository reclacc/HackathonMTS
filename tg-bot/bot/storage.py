"""Кэш последнего маршрута; при промахе — загрузка с бэкенда GET /api/v1/track/{user_id}."""

from bot.api_client import api
from bot.schemas import TrackResponse

_tracks: dict[int, TrackResponse] = {}


def save_track(user_id: int, track: TrackResponse) -> None:
    _tracks[user_id] = track


def get_track(user_id: int) -> TrackResponse | None:
    return _tracks.get(user_id)


async def resolve_track(user_id: int) -> TrackResponse | None:
    """Память → API; при успехе с сервера кладёт маршрут в кэш."""
    track = get_track(user_id)
    if track is not None:
        return track
    track = await api.get_user_track(user_id)
    if track is not None:
        save_track(user_id, track)
    return track
