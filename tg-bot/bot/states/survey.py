from aiogram.fsm.state import State, StatesGroup


class SurveyStates(StatesGroup):
    goal = State()
    sphere = State()
    current_level = State()
    skills = State()
    preferred_format = State()
    hours_per_week = State()
    motivation = State()
    confirm = State()
