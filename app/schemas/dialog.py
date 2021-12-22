from uuid import UUID
from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.schemas.channel import ChannelSchema
from app.schemas.user import User


class RoomIdSchema(BaseModel):
    room_id: str

class DialogSchema(BaseModel):
    id: UUID
    number_id: Optional[int]
    created: datetime
    notification: int
    user_id: Optional[int]
    channel_id: int
    channel: ChannelSchema
    user: Optional[User]

    class Config:
        orm_mode = True
        

class MessageSchema(BaseModel):
    id: UUID
    room_id: Optional[str]
    is_superuser: bool
    text: str
    created: datetime
    updated: Optional[datetime]
    user: Optional[User]
    file: Optional[str]

    class Config:
        orm_mode = True


class EditedMessage(RoomIdSchema):
    message_id: UUID 
    text: str


class CreateMessageSchema(BaseModel):
    room_id: Optional[str]
    text: Optional[str]
    file: Optional[str]
    information: Optional[dict]

    class Config:
        orm_mode = True
        

class InformationSchema(BaseModel):
    information: Optional[dict]