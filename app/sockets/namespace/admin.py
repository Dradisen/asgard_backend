from datetime import datetime

from sqlalchemy.orm import Session

from app.core.decorators import validate_data
from app.sockets.server import sio, get_db
from app.api.depends import AuthHandler
from app.schemas.dialog import MessageSchema, RoomIdSchema, CreateMessageSchema, EditedMessage
from app.models.dialog import Dialog, Message
from app.models.channel import Channel
from app.models.user import User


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