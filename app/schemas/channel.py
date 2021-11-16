from typing import List, Optional
from pydantic import BaseModel

from app.schemas.user import User

class BaseChannel(BaseModel):
    color_client: Optional[str]
    color_background: Optional[str]
    color_operator: Optional[str]

class ChannelSchema(BaseModel):
    id: int
    title: str
    site: str
    users: List[User] = []

    class Config:
        orm_mode = True

class CreateChannelSchema(BaseModel):
    site: str
    title: str
    users: List[int] = []