from typing import List
from pydantic import BaseModel

from users.schemas import User

class ChannelSchema(BaseModel):
    id: int
    site: str
    users: List[User] = []

class CreateChannelSchema(BaseModel):
    site: str
    users: List[int] = []