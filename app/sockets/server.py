import socketio
from typing import Generator

from app.db.session import SessionLocal


sio = socketio.AsyncServer(
    async_mode='asgi',
    cors_allowed_origins='*'
)


def get_db() -> Generator:
    try:
        db = SessionLocal()
        yield db
    finally:
        db.close()