# from starlette.staticfiles import StaticFiles
import uuid
import socketio
from socketio.exceptions import ConnectionRefusedError
from datetime import timedelta, datetime
from fastapi import FastAPI, HTTPException, Response
from fastapi import Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from socketio import namespace
from sqlalchemy.orm.session import Session
from users.models import User
from core.auth import AuthHandler
from core.schemas import RefreshToken
from core.settings import get_db

from dialogs.models import Message, Dialog
from channels.models import Channel
from dialogs.schemas import MessageSchema, DialogSchema, RoomIdSchema

from settings.variables import settings

# There is some complexity in setting up Fastapi combined with socketio
# https://github.com/tiangolo/fastapi/issues/129


fast_app = FastAPI(
    openapi_url='/docs/openapi.json',
    docs_url='/docs/docs',
    redoc_url='/docs/redoc'
)
fast_app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
sio = socketio.AsyncServer(
    async_mode='asgi',
    cors_allowed_origins='*',
)
app = socketio.ASGIApp(
    socketio_server=sio,
    other_asgi_app=fast_app,
    socketio_path='/socket.io/'
)

from core.decorators import validate_data
# =======================================================================
# ===================USER SOCKETS========================================

@sio.event(namespace='/')
async def connect(sid, environ):
    print(f'USER CONNECT {sid}')
    await sio.save_session(sid, {'environ': environ})

@sio.on('user:enter_room', namespace='/')
@validate_data(schema=RoomIdSchema)
async def enter_in_room(sid, data, db: Session = next(get_db())):
    print(f"USER {sid} JOIN IN ROOM {data.room_id}")
    messages = [MessageSchema.from_orm(item).dict() for item in db.query(Message).filter(Message.dialog_id == data.room_id).all()]
    sio.enter_room(sid, data.room_id)
    await sio.emit('user:get_messages', messages)    

@sio.on('user:send_message', namespace='/')
@validate_data(schema=MessageSchema)
async def send_message(sid, data, db: Session = next(get_db())):
    """Отправка сообщения от клиента на стороннем сервисе"""
    print(f'USER SEND: {data}')
    session = await sio.get_session(sid)
    origin_url = session['environ']['HTTP_ORIGIN']
    channel = db.query(Channel).filter(Channel.site == origin_url).scalar()
    if channel is None:
        raise ConnectionRefusedError('domain not have permissions')

    uuid = data.room_id
    if data.room_id is None:
        new_dialog = Dialog(channel_id=channel.id)
        db.add(new_dialog)
        db.commit()
        db.flush()
        uuid = new_dialog.id
        new_message = Message(text=data.text, dialog_id=uuid)
        db.add(new_message)
        db.commit()
        db.flush()
        dialogs = [DialogSchema.from_orm(item).json() for item in db.query(Dialog).filter(Dialog.is_closed == False).all()]
        sio.enter_room(sid, new_dialog.id)
        await sio.emit('admin:update_dialogs', dialogs, namespace='/admin')
        await sio.emit('user:get_id_chat', {'room_id': str(new_dialog.id)}, to=sid)
        return
    
    new_message = Message(text=data.text, dialog_id=uuid)
    db.add(new_message)
    db.commit()
    db.flush()
    dialogs = [DialogSchema.from_orm(item).json() for item in db.query(Dialog).filter(Dialog.is_closed == False).all()]
    await sio.emit('admin:update_dialogs', dialogs, namespace='/admin')
    await sio.emit('admin:message', data=data.dict(), room=str(uuid), namespace='/admin')
    

@sio.event(namespace='/')
async def disconnect(sid):
    print('disconnect ', sid)


# =======================================================================
# ===================ADMIN SOCKETS=======================================

@sio.event(namespace='/admin')
async def connect(sid, environ, token, db: Session = next(get_db())):
    print(f'ADMIN CONNECT {sid}')
    if token is None:
        raise ConnectionRefusedError('authentication failed')
    email = AuthHandler.decode_token(token['access_token'])
    usr = db.query(User).filter(User.email == email).scalar()
    await sio.save_session(sid, {'environ': environ, '__user': usr}, namespace='/admin')


@sio.event(namespace='/admin')
async def disconnect(sid):
    print('disconnect ', sid)

@sio.on('admin:enter_room', namespace='/admin')
@validate_data(schema=RoomIdSchema)
async def enter_in_room(sid, data: RoomIdSchema, db: Session = next(get_db())):
    print(f"SUPERUSER {sid} JOIN IN ROOM {data.room_id}")
    dialog = db.query(Dialog).filter(Dialog.id == data.room_id).scalar()
    session = await sio.get_session(sid=sid, namespace='/admin')
    if dialog.user_id is None:
        dialog.user_id = session['__user'].id
        db.commit()
    elif (dialog.user_id != session['__user'].id) or not session['__user'].is_superuser:
        raise ConnectionRefusedError('room is ready for superuser')
    sio.enter_room(sid, data.room_id, namespace='/admin')

@sio.on('admin:leave_room', namespace='/admin')
@validate_data(schema=RoomIdSchema)
def enter_in_room(sid, data):
    print(f"SUPERUSER {sid} LEAVE IN ROOM {data.room_id}")
    sio.leave_room(sid, data.room_id)


@sio.on('admin:send_message', namespace='/admin')
@validate_data(schema=MessageSchema)
async def send_message(sid, data, db: Session = next(get_db())):
    """Отправка сообщения от клиента на стороннем сервисе"""
    session = await sio.get_session(sid, namespace='/admin')
    new_message = Message(text=data.text, dialog_id=data.room_id, is_superuser=True)
    db.add(new_message)
    db.commit()
    db.flush()
    await sio.emit('user:get_message', data.dict(),room=data.room_id, namespace='/')

# ==============================================================================

#  File serving, api serving by Fastapi etc
fast_app.mount("/media", StaticFiles(directory="media"), name="media")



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
def refresh_token(token: RefreshToken, db: Session = Depends(get_db)):
    usr = db.query(User).filter(User.refresh_token == uuid.UUID(token.refresh_token)).scalar()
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
from dialogs.route import router as router_dialogs

fast_app.include_router(router.router)
fast_app.include_router(router_channels)
fast_app.include_router(router_dialogs)