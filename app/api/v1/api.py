from fastapi import APIRouter

from app.api.v1.endpoints import channel, dialog, login, user

api_router = APIRouter()

api_router.include_router(login.router,  tags=['authentication'])
api_router.include_router(channel.router, prefix='/channels', tags=['channels'])
api_router.include_router(dialog.router, prefix='/channels', tags=['dialogs'])
api_router.include_router(user.router, prefix='/channels', tags=['users'])