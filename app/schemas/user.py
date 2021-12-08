
from pydantic import BaseModel
from typing import Optional


class BaseUserModel(BaseModel):
    email: str


class CreateUser(BaseUserModel):
    password: str
    name: Optional[str]
    surname: Optional[str]
    photo: Optional[str]
    is_superuser: Optional[bool]
    is_active: Optional[bool]

class ChangePassword(BaseModel):
    old_password: str
    new_password: str

class LoginUser(BaseUserModel):
    password: str

class UpdateUser(BaseModel):
    email: Optional[str]
    name: Optional[str]
    photo: Optional[str]
    surname: Optional[str]
    is_superuser: Optional[bool]
    is_active: Optional[bool]


class User(BaseUserModel):
    id: int
    name: Optional[str]
    photo: Optional[str]
    surname: Optional[str]
    is_admin: Optional[bool]
    is_superuser: Optional[bool]

    class Config:
        orm_mode = True