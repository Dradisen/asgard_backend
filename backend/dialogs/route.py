from typing import List
from fastapi import APIRouter, Depends
from fastapi.exceptions import HTTPException
from sqlalchemy.orm.session import Session
from sqlalchemy.orm.exc import NoResultFound
from sqlalchemy import or_
from core.auth import AuthHandler
from core.settings import get_db

from .models import Dialog, Message
from users.models import User
from .schemas import DialogSchema, MessageSchema, MessageSchemaAdmin


router = APIRouter(prefix='/dialogs', tags=['dialogs'])

@router.get('/', response_model=List[DialogSchema])
def message_list(db: Session=Depends(get_db), username=Depends(AuthHandler.auth_wrapper)):
    return db.query(Dialog).all()

# @router.get('/{room_id}/is_ready', response_model=List[MessageSchemaAdmin])
# def message_list(room_id: str, db: Session=Depends(get_db), username=Depends(AuthHandler.auth_wrapper)):
#     return db.query(db.query(Dialog).filter(Dialog.id == room_id, Dialog.user_id == None).exists()).scalar() 

@router.get('/{room_id}/messages', response_model=List[MessageSchemaAdmin])
def message_list(room_id: str, db: Session=Depends(get_db), username=Depends(AuthHandler.auth_wrapper)):
    return db.query(Message).filter(Message.dialog_id == room_id).all()