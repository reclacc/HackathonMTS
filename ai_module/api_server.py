import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from loguru import logger

from tutor import generate_route, rebuild_route

app = FastAPI(title="Progressors AI API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

# ---------- МОДЕЛИ (ключи как в OpenAPI) ----------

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

class AvailableMaterialsRequest(BaseModel):
    profile: UserProfileRequest
    available_materials: List[Material]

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
    action: str
    current_track: Optional[TrackResponse] = None
    profile: Optional[UserProfileRequest] = None
    available_materials: Optional[List[Material]] = None

class FeedbackResponse(BaseModel):
    status: str
    message: str
    is_track_updated: bool
    new_track: Optional[TrackResponse] = None

# ---------- ЭНДПОИНТЫ ----------

@app.get("/api/health")
async def health():
    return {"status": "ok"}

@app.post("/api/v1/profile", response_model=TrackResponse)
async def create_profile(request: AvailableMaterialsRequest):
    logger.info(f"Генерация для user_id={request.profile.user_id}")
    profile_dict = request.profile.model_dump()
    materials_list = [m.model_dump() for m in request.available_materials]
    route = await generate_route(profile_dict, materials_list)
    
    if not route or not route.get("steps"):
        raise HTTPException(500, "Не удалось сгенерировать")
    
    return TrackResponse(
        track_title=route.get("title", ""),
        track_description=route.get("description", ""),
        steps=[
            TrackStep(
                step_number=s.get("number", i+1),
                total_steps=len(route["steps"]),
                title=s.get("title", ""),
                skill=s.get("skill", ""),
                why_needed=s.get("why_important", ""),
                career_impact=s.get("career_impact", ""),
                materials=[Material(**m) for m in s.get("materials", [])],
                completion_criteria=s.get("completion_criteria", "")
            )
            for i, s in enumerate(route["steps"])
        ]
    )

@app.post("/api/v1/feedback", response_model=FeedbackResponse)
async def feedback(request: StepFeedbackRequest):
    logger.info(f"Фидбек: {request.action}")
    
    if request.action in ("too_hard", "too_easy") and request.profile and request.current_track:
        profile_dict = request.profile.model_dump()
        current_dict = {
            "title": request.current_track.track_title,
            "description": request.current_track.track_description,
            "steps": [
                {
                    "number": s.step_number, "title": s.title, "skill": s.skill,
                    "why_important": s.why_needed, "career_impact": s.career_impact,
                    "materials": [m.model_dump() for m in s.materials],
                    "completion_criteria": s.completion_criteria
                }
                for s in request.current_track.steps
            ]
        }
        materials_list = [m.model_dump() for m in (request.available_materials or [])]
        fb = "слишком сложно" if request.action == "too_hard" else "слишком просто"
        new_route = await rebuild_route(profile_dict, current_dict, fb, materials_list)
        
        if new_route and new_route.get("steps"):
            return FeedbackResponse(
                status="success", message="Маршрут обновлён", is_track_updated=True,
                new_track=TrackResponse(
                    track_title=new_route.get("title", ""),
                    track_description=new_route.get("description", ""),
                    steps=[
                        TrackStep(
                            step_number=s.get("number", i+1),
                            total_steps=len(new_route["steps"]),
                            title=s.get("title", ""), skill=s.get("skill", ""),
                            why_needed=s.get("why_important", ""),
                            career_impact=s.get("career_impact", ""),
                            materials=[Material(**m) for m in s.get("materials", [])],
                            completion_criteria=s.get("completion_criteria", "")
                        )
                        for i, s in enumerate(new_route["steps"])
                    ]
                )
            )
    
    return FeedbackResponse(status="success", message="OK", is_track_updated=False)
