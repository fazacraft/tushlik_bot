from aiogram import Router

from . import admin, common, lunch, onboarding, profile, restaurant, stats


def build_root_router() -> Router:
    router = Router(name="root")
    router.include_router(common.router)  # /cancel must run before state handlers
    router.include_router(onboarding.router)
    router.include_router(restaurant.router)
    router.include_router(lunch.router)
    router.include_router(profile.router)
    router.include_router(stats.router)
    router.include_router(admin.router)
    return router
