from datetime import datetime
from typing import Optional
from pydantic import BaseModel
from uuid import UUID
from channels.schemas import ChannelSchema

class RoomIdSchema(BaseModel):
    room_id: str

class DialogSchema(BaseModel):
    id: UUID
    number: Optional[int]
    created: datetime
    notification: int
    user_id: Optional[int]
    channel_id: int
    channel: ChannelSchema

    class Config:
        orm_mode = True
        

class MessageSchemaAdmin(BaseModel):
    room_id: Optional[str]
    is_superuser: bool
    text: str
    created: datetime
    updated: Optional[datetime]

    class Config:
        orm_mode = True


class MessageSchema(BaseModel):
    room_id: Optional[str]
    text: str

    class Config:
        orm_mode = True