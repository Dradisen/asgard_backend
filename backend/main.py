# from starlette.staticfiles import StaticFiles
import uuid
import socketio

from datetime import timedelta, datetime
from fastapi import FastAPI, HTTPException, Response
from fastapi import Depends
from sqlalchemy.orm.session import Session
from users.models import User
from core.auth import AuthHandler
from core.settings import get_db

from dialogs.models import Message, Dialog
from channels.models import Channel
from dialogs.schema import MessageSchema, DialogSchema, RoomIdSchema

from settings.variables import settings

# There is some complexity in setting up Fastapi combined with socketio
# https://github.com/tiangolo/fastapi/issues/129


fast_app = FastAPI(
    openapi_url='/docs/openapi.json',
    docs_url='/docs/docs',
    redoc_url='/docs/redoc'
)
sio = socketio.AsyncServer(
    async_mode='asgi',
    cors_allowed_origins='*',
    cookie='x-access-token'
)
app = socketio.ASGIApp(
    socketio_server=sio,
    other_asgi_app=fast_app,
    socketio_path='/socket.io/'
)

from core.decorators import validate_data

@sio.event
async def connect(sid, environ):
    print(dir(sio))
    if settings.API_URL == environ['HTTP_ORIGIN']:
        pass
    await sio.save_session(sid, {'environ': environ})

@sio.on('user:enter_room')
@validate_data(schema=RoomIdSchema)
def enter_in_room(sid, data):
    print(f"USER {sid} JOIN IN ROOM {data.room_id}")
    sio.enter_room(sid, data.room_id)

@sio.on('admin:enter_room', namespace='/admin')
@validate_data(schema=RoomIdSchema)
def enter_in_room(sid, data: RoomIdSchema, db: Session = next(get_db())):
    print(f"SUPERUSER {sid} JOIN IN ROOM {data.room_id}")
    # dialog = db.query(Dialog).filter(Dialog.id == data.room_id).scalar()
    sio.enter_room(sid, data.room_id)

@sio.on('admin:leave_room', namespace='/admin')
@validate_data(schema=RoomIdSchema)
def enter_in_room(sid, data):
    print(f"SUPERUSER {sid} LEAVE IN ROOM {data.room_id}")
    sio.leave_room(sid, data.room_id)


@sio.on('admin:send_message', namespace='/admin')
@validate_data(schema=MessageSchema)
async def send_message(sid, data, db: Session = next(get_db())):
    """Отправка сообщения от клиента на стороннем сервисе"""
    session = await sio.get_session(sid)
    

    

@sio.on('user:send_message')
@validate_data(schema=MessageSchema)
async def send_message(sid, data, db: Session = next(get_db())):
    """Отправка сообщения от клиента на стороннем сервисе"""
    session = await sio.get_session(sid)
    origin_url = session['environ']['HTTP_ORIGIN']
    channel = db.query(Channel).filter(Channel.site == origin_url).scalar()
    if channel is None:
        return

    uuid = data.room_id
    if data.room_id is None:
        new_dialog = Dialog(channel_id=channel.id)
        db.add(new_dialog)
        db.commit()
        db.flush()
        uuid = new_dialog.id
        new_message = Message(text=data.message, dialog_id=uuid)
        db.add(new_message)
        db.commit()
        db.flush()
        dialogs = [DialogSchema.from_orm(item).dict() for item in db.query(Dialog).filter(is_closed=False).all()]
        await sio.emit('admin:update_dialogs', dialogs, namespace='/admin')
        await sio.emit('user:get_id_chat', {'room_id': str(new_dialog.id)}, to=sid)
        return
    
    new_message = Message(text=data.message, dialog_id=uuid)
    db.add(new_message)
    db.commit()
    db.flush()
    dialogs = [DialogSchema.from_orm(item).dict() for item in db.query(Dialog).filter(is_closed=False).all()]
    await sio.emit('admin:update_dialogs', dialogs, namespace='/admin')
    await sio.emit('admin:message', data=data.dict(), room=str(uuid), namespace='/admin')
    

@sio.event
def disconnect(sid):
    print('disconnect ', sid)


#  File serving, api serving by Fastapi etc

# fast_app.mount("/static", StaticFiles(directory="static"), name="static")



from users.schemas import LoginUser
@fast_app.post('/login')
def login_user(user: LoginUser, db: Session = Depends(get_db)):
    user = AuthHandler.authenticate_user(db, user, user.password)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=30)
    access_token = AuthHandler.encode_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    refresh_token = AuthHandler.create_refresh_token(db, user)
    return {"access_token": access_token, "refresh_token": refresh_token}


@fast_app.post('/refresh')
def refresh_token(refresh_token: str, db: Session = Depends(get_db)):
    print(uuid.UUID(refresh_token))
    usr = db.query(User).filter(User.refresh_token == uuid.UUID(refresh_token)).scalar()
    print("RT: ", usr)
    if usr is None:
        raise HTTPException(
            status_code=401,
            detail="refresh token invalid",
            headers={"WWW-Authenticate": "Bearer"})
    if usr.expires_in < datetime.now():
        raise HTTPException(
            status_code=401,
            detail="token expires",
            headers={"WWW-Authenticate": "Bearer"})

    access_token = AuthHandler.encode_token(
        data={"sub": usr.email}, expires_delta=timedelta(minutes=30)
    )
    refresh_token = AuthHandler.create_refresh_token(db, usr)
    return {"access_token": access_token, "refresh_token": refresh_token}

from users import router
from channels.route import router as router_channels
fast_app.include_router(router.router)
fast_app.include_router(router_channels)