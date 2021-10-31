from typing import List
from fastapi import APIRouter, Depends
from fastapi.exceptions import HTTPException
from sqlalchemy.orm.session import Session
from sqlalchemy.orm.exc import NoResultFound
from sqlalchemy import or_
from core.auth import AuthHandler
from core.settings import get_db

from .models import Channel
from users.models import User
from .schemas import BaseChannel, ChannelSchema, CreateChannelSchema


router = APIRouter(prefix='/channels', tags=['channel'])


@router.get('/', response_model=List[ChannelSchema])
def channel_list(db: Session=Depends(get_db), username=Depends(AuthHandler.auth_wrapper)):
    if(username.is_admin or username.is_superuser):
        return db.query(Channel).all()
    return db.query(Channel).filter(Channel.users.any(User.id.in_([username.id]))).all()


@router.put('/')
def create_channel(channel: CreateChannelSchema, db: Session=Depends(get_db), username=Depends(AuthHandler.auth_wrapper)):
    data = channel.dict()
    users = data.pop('users')
    cnl = db.query(Channel).filter(Channel.site == data['site']).scalar()
    if cnl is not None:
        raise HTTPException(status_code=400, detail='channel exist')
    channel = Channel(**data)
    for usr in db.query(User).filter(or_(User.id.in_(users), User.is_superuser==True, User.is_admin == True)).all():
        channel.users.append(usr)
    db.add(channel)
    db.commit()
    db.refresh
    return data

@router.get('/{id}')
def channel(id: int, db: Session=Depends(get_db)):
    try:
        channel = db.query(Channel).filter(Channel.id == id).one()
    except NoResultFound:
        raise HTTPException(status_code=404, detail='Канал не найден')
    return channel


@router.put('/{channel_id}/users/{usr_id}', description='Добавление пользователя в канал')
def channel_users_add(channel_id: int, usr_id: int, db: Session=Depends(get_db), username=Depends(AuthHandler.auth_wrapper)):
    if not username.is_superuser:
        raise HTTPException(status_code=403, detail='Доступ запрещён')
    usr = db.query(User).filter(User.id == usr_id).scalar()
    if usr is None:
        raise HTTPException(status_code=400, detail='Пользователь не найден')
    channel = db.query(Channel).filter(Channel.id == channel_id).scalar()
    if channel is None:
        raise HTTPException(status_code=400, detail='Канал не найден')
    channel.users.append(usr)
    db.commit()
    db.flush()
    return {'detail': f'Пользователь {usr.name} добавлен в канал {channel.id}'}

@router.patch('/{id}', response_model=BaseChannel)
def update_channel(id: int, channel: BaseChannel, db: Session=Depends(get_db), username=Depends(AuthHandler.auth_wrapper)):
    print(channel.dict(exclude_unset=True))
    db.query(Channel).filter(Channel.id == id).update(channel.dict(exclude_unset=True))
    db.commit()
    return db.query(Channel).filter(Channel.id == id).scalar()

@router.delete('/{channel_id}/users/{usr_id}', description='Удаление пользоватля из канала')
def channel_users(channel_id: int, usr_id: int, db: Session=Depends(get_db), username=Depends(AuthHandler.auth_wrapper)):
    if not username.is_superuser:
        raise HTTPException(status_code=403, detail='Доступ запрещён')
    usr = db.query(User).filter(User.id == usr_id).scalar()
    if usr is None:
        raise HTTPException(status_code=400, detail='Пользователь не найден')
    channel = db.query(Channel).filter(Channel.id == channel_id).scalar()
    if channel is None:
        raise HTTPException(status_code=400, detail='Канал не найден')
    if usr in channel.users:
        channel.users.remove(usr)
        db.commit()
        db.flush()
        return {'detail': f'Пользователь {usr.name} удалён из канала {channel.id}'}
    raise HTTPException(status_code=400, detail='Пользователя не существует в этом канале')


@router.get('/{id}/users')
def channel_users(id: int, db: Session=Depends(get_db)):
    result = db.query(User).join(Channel.users).filter(Channel.id == id).all()
    return result

@router.get('/users/{id}')
def channel_users(id: int, db: Session=Depends(get_db)):
    return db.query(Channel).filter(Channel.users.any(User.id.in_([id]))).all()