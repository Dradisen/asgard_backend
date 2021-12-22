import random
from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File
from fastapi.exceptions import HTTPException
from sqlalchemy.orm.session import Session
from sqlalchemy.orm.exc import NoResultFound
from sqlalchemy import or_, alias
from sqlalchemy.sql.functions import func, count

from app.api.depends import AuthHandler, get_db

from app.models.dialog import Dialog, Message
from app.models.user import User
from app.schemas.dialog import DialogSchema, MessageSchema
from app.core.config import settings
from sqlalchemy import nullslast

router = APIRouter()


@router.get('/news', response_model=List[DialogSchema])
def news_list(db: Session=Depends(get_db), username=Depends(AuthHandler.auth_wrapper)):
    if username.is_superuser:
        return db.query(Dialog).filter(Dialog.user_id == username.id, Dialog.notification > 0)\
            .order_by(Dialog.created.desc(), Dialog.notification).all()
    ids = [item.id for item in username.channels]
    result = db.query(Dialog).filter(Dialog.user_id == username.id, Dialog.notification > 0, Dialog.channel_id.in_(ids))\
        .order_by(Dialog.created.desc(), Dialog.notification).all()
    print(result)
    for i in result:
        print("MESSAGES: ", i.messages)
    return result


@router.post('/upload')
def upload_file(file: UploadFile = File(...), db: Session=Depends(get_db)):
    import os
    path = [0,1,2,3,4,5,6,7,8,9]
    path_1 = str(random.choice(path))
    path_2 = str(random.choice(path))
    abs_path = os.path.join(
        os.path.dirname(settings.BASE_DIR), 
        'media',
        path_1,
        path_2
    )
    os.makedirs(abs_path, exist_ok=True)
    file_location = os.path.join(abs_path, file.filename)
    relative_path = os.path.join('media', path_1, path_2, file.filename)
    with open(file_location, 'wb+') as file_object:
        file_object.write(file.file.read())

    return {"filename": relative_path}


@router.get('/self', response_model=List[DialogSchema])
def self_list(db: Session=Depends(get_db), username=Depends(AuthHandler.auth_wrapper)):
    if username.is_superuser:
        return db.query(Dialog).filter(Dialog.user_id == username.id)\
            .order_by(Dialog.created.desc(), Dialog.notification).all()
    ids = [item.id for item in username.channels]
    return db.query(Dialog).filter(Dialog.user_id == username.id, Dialog.channel_id.in_(ids))\
        .order_by(Dialog.created.desc(), Dialog.notification).all()


@router.get('/closed', response_model=List[DialogSchema])
def closed_list(db: Session=Depends(get_db), username=Depends(AuthHandler.auth_wrapper)):
    if username.is_superuser:
        return db.query(Dialog).filter(Dialog.is_closed == True)\
            .order_by(Dialog.created.desc(), Dialog.notification).all()
    ids = [item.id for item in username.channels]
    return db.query(Dialog).filter(Dialog.is_closed == True, Dialog.channel_id.in_(ids))\
        .order_by(Dialog.created.desc(), Dialog.notification).all()


@router.get('/{room_id}/messages', response_model=List[MessageSchema])
def message_list(room_id: str, db: Session=Depends(get_db), username=Depends(AuthHandler.auth_wrapper)):
    return db.query(Message).filter(Message.dialog_id == room_id).order_by(Message.created).all()

@router.get('/{room_id}/attributes')
def message_list(room_id: str, db: Session=Depends(get_db), username=Depends(AuthHandler.auth_wrapper)):
    dialog = db.query(Dialog).filter(Dialog.id == room_id).scalar()
    if dialog is None:
        raise HTTPException(400, 'Атрибуты не найдены')
    print(dialog.information)
    return dialog.information


@router.get('')
def message_list(db: Session=Depends(get_db), username=Depends(AuthHandler.auth_wrapper)):
    user_1 = alias(User, 'user_1')
    result = []
    # subq = db.query(Message.text).filter(Message.dialog_id == Dialog.id).order_by(Message.created.desc()).limit(1).subquery()
    if username.is_superuser:
        items = db.query(Dialog, count(Message.id)).join(Message).group_by(Dialog, user_1)\
            .filter(Dialog.is_closed == False)\
            .order_by(nullslast(Dialog.updated.desc()), Dialog.created.desc(), Dialog.notification).all()
        for item, count_message in items:
            result.append({**DialogSchema.from_orm(item).dict(), 'count_message': count_message})
        return result
    ids = [item.id for item in username.channels]
    items = db.query(Dialog, count(Message.id)).select_from(Dialog).join(Message).group_by(Dialog, user_1)\
        .filter(
            or_(Dialog.user_id == None, Dialog.user_id == username.id), 
            Dialog.channel_id.in_(ids),
            Dialog.is_closed == False
        ).order_by(
            nullslast(Dialog.updated.desc()),
            Dialog.created.desc(),
            Dialog.notification
        ).all()
    for item, count_message in items:
        result.append({**DialogSchema.from_orm(item).dict(), 'count_message': count_message})
    return result