from aiogram import Router

from bot.handlers import common, feedback, survey, track

router = Router()
router.include_router(common.router)
router.include_router(survey.router)
router.include_router(track.router)
router.include_router(feedback.router)
