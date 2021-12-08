

import os
from typing import List

from fastapi import APIRouter, Depends
from fastapi.exceptions import HTTPException

from sqlalchemy.orm.session import Session
from sqlalchemy.orm.exc import NoResultFound
from sqlalchemy import or_

from app.api.depends import AuthHandler, get_db

from app.models.channel import Channel
from app.models.user import User
from app.schemas.channel import BaseChannel, ChannelSchema, CreateChannelSchema
from app.core.config import settings

router = APIRouter()


@router.get('/colors', response_model=BaseChannel)
def channel_remote_colors(site: str, db: Session=Depends(get_db)):
    try:
        channel = db.query(
            Channel.color_background,
            Channel.color_client,
            Channel.color_operator
        ).filter(Channel.site == site).one()
    except NoResultFound:
        raise HTTPException(status_code=404, detail='Канал не найден')
    return channel
    
@router.get('/{id}')
def channel(id: int, db: Session=Depends(get_db)):
    try:
        channel = db.query(Channel).filter(Channel.id == id).one()
    except NoResultFound:
        raise HTTPException(status_code=404, detail='Канал не найден')
    return channel


@router.get('/{id}/colors', response_model=BaseChannel)
def channel_colors(id: int, db: Session=Depends(get_db), username=Depends(AuthHandler.auth_wrapper)):
    try:
        channel = db.query(
            Channel.color_background,
            Channel.color_client,
            Channel.color_operator
        ).filter(Channel.id == id).one()
    except NoResultFound:
        raise HTTPException(status_code=404, detail='Канал не найден')
    return channel

@router.patch('/{id}/colors')
def channel_update_colors(colors: BaseChannel, id: int, db: Session=Depends(get_db), username=Depends(AuthHandler.auth_wrapper)):
    try:
        channel = db.query(Channel).filter(Channel.id == id).one()
        channel.color_background = colors.color_background
        channel.color_client = colors.color_client
        channel.color_operator = colors.color_operator
        db.commit()
        db.flush()
    except NoResultFound:
        raise HTTPException(status_code=404, detail='Канал не найден')
    return channel


@router.get('/{id}/script')
def channel_script(id: int, db: Session=Depends(get_db), username=Depends(AuthHandler.auth_wrapper)):
    import glob
    
    root_dir = os.path.dirname(os.path.dirname(settings.BASE_DIR))
    path_js = os.path.join(root_dir, 'asgard_external_chat', 'static', 'js', '*.chunk.js')
    path_js_1 = os.path.join(root_dir, 'asgard_external_chat', 'static', 'js', 'runtime-main.*.js')
    path_css = os.path.join(root_dir, 'asgard_external_chat', 'static', 'css', '*.chunk.css')
    scripts_js = glob.glob(path_js) + glob.glob(path_js_1)
    scripts_css = glob.glob(path_css)

    format_css = []
    for item in scripts_css:
        file = os.path.basename(item)
        path_url_css = os.path.join(settings.API_URL, 'scripts', 'static', 'css', file)
        format = f"""<link href="{path_url_css}" rel="stylesheet">"""
        format_css.append(format)

    format_js = []
    for item in scripts_js:
        file = os.path.basename(item)
        path_url_js = os.path.join(settings.API_URL, 'scripts', 'static', 'js', file)
        format = f"""<script src="{path_url_js}"></script>"""
        format_js.append(format)

    css_files = '\n'.join(format_css)
    js_files = '\n'.join(format_js)
    try:
        root_div = f"""
            {css_files}
            ...
            <div id="as_chat"></div>
            ...
            {js_files}
        """
    except NoResultFound:
        raise HTTPException(status_code=404, detail='Канал не найден')
    return root_div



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


@router.get('', response_model=List[ChannelSchema])
def channel_list(db: Session=Depends(get_db), username=Depends(AuthHandler.auth_wrapper)):
    if(username.is_admin or username.is_superuser):
        return db.query(Channel).all()
    return db.query(Channel).filter(Channel.users.any(User.id.in_([username.id]))).all()


@router.put('')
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