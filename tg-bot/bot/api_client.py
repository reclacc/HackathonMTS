"""HTTP-клиент для взаимодействия с FastAPI-бэкендом."""

from __future__ import annotations

import asyncio
import json as json_lib
import logging
from typing import TypeVar

import aiohttp
from aiohttp import ClientError
from pydantic import BaseModel, ValidationError

from bot.config import settings
from bot.schemas import (
    FeedbackResponse,
    StepFeedbackRequest,
    TrackResponse,
    UserProfileRequest,
)

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class ApiError(Exception):
    def __init__(self, message: str, status: int | None = None) -> None:
        super().__init__(message)
        self.status = status


class BackendClient:
    def __init__(self, base_url: str | None = None) -> None:
        self._base_url = (base_url or settings.api_base_url).rstrip("/")

    async def _request(
        self,
        method: str,
        path: str,
        *,
        json: dict | None = None,
        model: type[T],
    ) -> T:
        url = f"{self._base_url}{path}"
        timeout = aiohttp.ClientTimeout(total=settings.api_timeout_sec)

        try:
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.request(method, url, json=json) as resp:
                    raw = await resp.text()
                    if resp.status >= 400:
                        raise ApiError(
                            f"Сервер ответил {resp.status}: {raw[:300]}",
                            resp.status,
                        )
                    try:
                        body = json_lib.loads(raw) if raw else {}
                    except ValueError as exc:
                        raise ApiError(
                            f"Некорректный JSON от сервера: {raw[:200]}"
                        ) from exc
                    try:
                        return model.model_validate(body)
                    except ValidationError as exc:
                        raise ApiError(
                            f"Ответ сервера не совпадает со схемой: {exc.errors()[:2]}"
                        ) from exc
        except asyncio.TimeoutError as exc:
            raise ApiError(
                f"Таймаут {settings.api_timeout_sec} с — бэкенд не ответил. "
                f"Проверьте {self._base_url}"
            ) from exc
        except ClientError as exc:
            raise ApiError(
                f"Нет связи с API ({self._base_url}): {exc}"
            ) from exc

    async def create_profile_and_generate_track(
        self, profile: UserProfileRequest
    ) -> TrackResponse:
        return await self._request(
            "POST",
            "/api/v1/profile",
            json=profile.model_dump(mode="json"),
            model=TrackResponse,
        )

    async def send_feedback(self, feedback: StepFeedbackRequest) -> FeedbackResponse:
        return await self._request(
            "POST",
            "/api/v1/feedback",
            json=feedback.model_dump(mode="json"),
            model=FeedbackResponse,
        )

    async def get_user_track(self, user_id: int) -> TrackResponse | None:
        try:
            return await self._request(
                "GET",
                f"/api/v1/track/{user_id}",
                model=TrackResponse,
            )
        except ApiError as exc:
            if exc.status == 404:
                return None
            raise


api = BackendClient()
