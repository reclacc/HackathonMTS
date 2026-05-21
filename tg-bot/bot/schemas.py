"""
Модели данных бота — зеркало backend/schemas.py для типизации API.
"""

from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class FeedbackAction(str, Enum):
    COMPLETED = "completed"
    TOO_HARD = "too_hard"
    TOO_EASY = "too_easy"
    NEW_TRACK = "new_track"


class UserProfileRequest(BaseModel):
    user_id: int
    goal: str
    sphere: str
    current_level: str
    skills: str
    preferred_format: str
    hours_per_week: int
    motivation: str


class Material(BaseModel):
    title: str
    url: str
    source: str
    duration: str
    description: str


class TrackStep(BaseModel):
    step_number: int
    total_steps: int
    title: str
    skill: str
    why_needed: str
    career_impact: str
    materials: List[Material]
    completion_criteria: str


class TrackResponse(BaseModel):
    track_title: str
    track_description: str
    steps: List[TrackStep]


class StepFeedbackRequest(BaseModel):
    user_id: int
    step_number: int
    action: FeedbackAction


class FeedbackResponse(BaseModel):
    status: str
    message: str
    is_track_updated: bool
    new_track: Optional[TrackResponse] = None


class SphereFeedbackRequest(BaseModel):
    user_id: int
    sphere: str
    goal: Optional[str] = None
    comment: Optional[str] = None
