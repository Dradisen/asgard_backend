# from starlette.staticfiles import StaticFiles
import uuid
import socketio
from socketio.exceptions import ConnectionRefusedError
from datetime import timedelta, datetime
from fastapi import FastAPI, HTTPException, Response
from fastapi import Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm.session import Session
from users.models import User
from core.auth import AuthHandler
from core.schemas import RefreshToken
from core.settings import get_db

from dialogs.models import Message, Dialog
from channels.models import Channel
from dialogs.schemas import CreateMessageSchema, DialogSchema, RoomIdSchema, \
    MessageSchema, EditedMessage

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
    for msg in messages:
        msg['id'] = str(msg['id'])
        msg['created'] = msg['created'].strftime('%Y-%m-%dT%H:%M:%S.%f')
    sio.enter_room(sid, data.room_id, namespace='/')
    dialog = db.query(Dialog).filter(Dialog.id == data.room_id).scalar()
    if dialog.user is not None:
        operator = {
            'id': dialog.user.id,
            'name': dialog.user.name,
            'photo': dialog.user.photo
        }
        await sio.emit('user:join_operator', operator, room=data.room_id, namespace='/')
    await sio.emit('user:get_messages', messages, namespace='/')

@sio.on('user:send_message', namespace='/')
@validate_data(schema=CreateMessageSchema)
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
        new_message = Message(text=data.text, dialog_id=uuid, file=data.file)
        db.add(new_message)
        db.commit()
        db.flush()
        sio.enter_room(sid, new_dialog.id)
        msg = MessageSchema.from_orm(new_message).dict()
        msg['id'] = str(msg['id'])
        msg['created'] = msg['created'].strftime('%Y-%m-%dT%H:%M:%S.%f')
        await sio.emit('admin:update_dialogs', namespace='/admin')
        await sio.emit('user:get_id_chat', {'room_id': str(new_dialog.id)}, to=sid)
        await sio.emit('user:message', msg, namespace='/')
        return
    
    
    new_message = Message(text=data.text, dialog_id=uuid, file=data.file)
    dialog = db.query(Dialog).filter(Dialog.id == uuid).one()
    dialog.notification = dialog.notification + 1
    db.add(new_message)
    db.commit()
    db.flush()
    msg = MessageSchema.from_orm(new_message).dict()
    msg['id'] = str(msg['id'])
    msg['created'] = msg['created'].strftime('%Y-%m-%dT%H:%M:%S.%f')

    await sio.emit('admin:update_dialogs', namespace='/admin')
    await sio.emit('admin:message', data=msg, room=str(uuid), namespace='/admin')
    await sio.emit('user:message', data=msg, namespace='/')
    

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
    print(f"USER {sid} JOIN IN ROOM {data.room_id}")
    dialog = db.query(Dialog).filter(Dialog.id == data.room_id).scalar()
    session = await sio.get_session(sid=sid, namespace='/admin')
    if dialog.user_id is None:
        dialog.user_id = session['__user'].id
        db.commit()
        db.flush()
    # elif (dialog.user_id != session['__user'].id) or not session['__user'].is_superuser:
    #     raise ConnectionRefusedError('room is ready for superuser')
    operator = {
        'id': session['__user'].id,
        'name': session['__user'].name,
        'photo': session['__user'].photo
    }
    sio.enter_room(sid, data.room_id, namespace='/admin')
    await sio.emit('admin:update_dialogs', namespace='/admin')
    await sio.emit('user:join_operator', data=operator, room=data.room_id, namespace='/')

@sio.on('admin:leave_room', namespace='/admin')
@validate_data(schema=RoomIdSchema)
async def enter_in_room(sid, data):
    print(f"USER {sid} LEAVE IN ROOM {data.room_id}")
    sio.leave_room(sid, data.room_id)
    await sio.emit('admin:update_dialogs', namespace='/admin')
    await sio.emit('user:leave_operator', room=data.room_id, namespace='/')


@sio.on('admin:leave_dialog', namespace='/admin')
@validate_data(schema=RoomIdSchema)
async def leave_dialog(sid, data, db: Session = next(get_db())):
    print(f"USER {sid} LEAVE DIALOG {data.room_id}")
    session = await sio.get_session(sid=sid, namespace='/admin')
    dialog = db.query(Dialog).filter(Dialog.id == data.room_id).scalar()
    if dialog.user_id is not None and dialog.user_id == session['__user'].id:
        dialog.user_id = None
        db.commit()
        db.flush()
    sio.leave_room(sid, data.room_id)
    await sio.emit('admin:update_dialogs', namespace='/admin')


@sio.on('admin:close_dialog', namespace='/admin')
@validate_data(schema=RoomIdSchema)
async def close_dialog(sid, data, db: Session = next(get_db())):
    print(f"USER {sid} CLOSE DIALOG {data.room_id}")
    dialog = db.query(Dialog).filter(Dialog.id == data.room_id).scalar()
    dialog.closed = datetime.now()
    db.commit()
    db.flush()
    await sio.emit('admin:update_dialogs', namespace='/admin')


@sio.on('admin:send_message', namespace='/admin')
@validate_data(schema=CreateMessageSchema)
async def send_message(sid, data, db: Session = next(get_db())):
    """Отправка сообщения от клиента на стороннем сервисе"""
    session = await sio.get_session(sid, namespace='/admin')
    new_message = Message(text=data.text, dialog_id=data.room_id, is_superuser=True, user_id=session['__user'].id, file=data.file)
    db.add(new_message)
    db.commit()
    db.flush()
    msg = MessageSchema.from_orm(new_message).dict()
    msg['id'] = str(msg['id'])
    msg['created'] = msg['created'].strftime('%Y-%m-%dT%H:%M:%S.%f')
    await sio.emit('user:message', msg, room=data.room_id, namespace='/')
    await sio.emit('admin:message', msg, room=data.room_id, namespace='/admin')


@sio.on('admin:edit_message', namespace='/admin')
@validate_data(schema=EditedMessage)
async def send_message(sid, data, db: Session = next(get_db())):
    """Изменение сообщения"""
    edit_msg = db.query(Message).filter(Message.id == data.message_id).one()
    edit_msg.text = data.text
    db.commit()
    db.flush()
    msg = MessageSchema.from_orm(edit_msg).dict()
    msg['id'] = str(msg['id'])
    msg['created'] = msg['created'].strftime('%Y-%m-%dT%H:%M:%S.%f')
    await sio.emit('user:edited', msg, room=data.room_id, namespace='/')
    await sio.emit('admin:edited', msg, room=data.room_id, namespace='/admin')


@sio.on('admin:read_message', namespace='/admin')
async def read_message(sid, data, db: Session = next(get_db())):
    """Сообщения прочитаны"""
    dialog = db.query(Dialog).filter(Dialog.id == data['room_id']).one()
    dialog.notification = 0
    db.commit()
    db.flush()
    # await sio.emit('admin:update_dialogs', namespace='/admin')


@sio.on('admin:delete_message', namespace='/admin')
async def send_message(sid, data, db: Session = next(get_db())):
    """Удаление сообщения"""
    print(data)
    edit_msg = db.query(Message).filter(Message.id == data['message_id']).one()
    db.delete(edit_msg)
    db.commit()
    db.flush()
    await sio.emit('user:deleted', {'id': data['message_id']}, room=data['room_id'], namespace='/')
    await sio.emit('admin:deleted', {'id': data['message_id']}, room=data['room_id'], namespace='/admin')

# ==============================================================================

#  File serving, api serving by Fastapi etc
fast_app.mount("/media", StaticFiles(directory="media"), name="media")



from users.schemas import LoginUser
@fast_app.post('/api/login')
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


@fast_app.post('/api/refresh')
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

fast_app.include_router(router.router, prefix='/api')
fast_app.include_router(router_channels, prefix='/api')
fast_app.include_router(router_dialogs, prefix='/api')