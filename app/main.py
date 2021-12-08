import socketio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.sockets.server import sio
from app.api.v1.api import api_router
from app.core.config import settings

from app.sockets.namespace.client import *
from app.sockets.namespace.admin import *

app = FastAPI(
    openapi_url=f'{settings.API_V1_STR}/openapi.json',
    docs_url=f'{settings.API_V1_STR}/docs',
    redoc_url=f'{settings.API_V1_STR}/redoc'
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

websocket_app = socketio.ASGIApp(socketio_server=sio, other_asgi_app=app)

app.include_router(api_router, prefix=settings.API_V1_STR)
app.add_websocket_route('/socket.io/', websocket_app)

# ==============================================================================
#  File serving, api serving by Fastapi etc
app.mount("/media", StaticFiles(directory="media"), name="media")