from datetime import datetime
from typing import Optional
from pydantic import BaseModel
from uuid import UUID

class RoomIdSchema(BaseModel):
    room_id: str

class DialogSchema(BaseModel):
    id: UUID
    created: datetime
    notification: int
    user_id: Optional[int]
    channel_id: int

    class Config:
        orm_mode = True



class MessageSchema(BaseModel):
    room_id: Optional[str]
    message: str