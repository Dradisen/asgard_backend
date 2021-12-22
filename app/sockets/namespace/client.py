from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import String
from app.core.decorators import validate_data
from app.sockets.server import sio, get_db
from app.schemas.dialog import MessageSchema, RoomIdSchema, \
    CreateMessageSchema, InformationSchema
from app.models.dialog import Dialog, Message
from app.models.channel import Channel


@sio.event(namespace='/')
async def connect(sid, environ):
    print(f'USER CONNECT {sid}')
    await sio.save_session(sid, {'environ': environ})

@sio.on('user:enter_room', namespace='/')
@validate_data(schema=RoomIdSchema)
async def enter_in_room(sid, data, db: Session = next(get_db())):
    print(f"USER {sid} JOIN IN ROOM {data.room_id}")
    messages = [MessageSchema.from_orm(item).dict() for item in db.query(Message).filter(Message.dialog_id == data.room_id).order_by(Message.created).all()]
    for msg in messages:
        msg['id'] = str(msg['id'])
        msg['created'] = msg['created'].strftime('%Y-%m-%dT%H:%M:%S.%f')
    
    dialog = db.query(Dialog).filter(Dialog.id == data.room_id).scalar()
    sio.enter_room(sid, data.room_id, namespace='/')
    
    if dialog.user is not None:
        operator = {
            'id': dialog.user.id,
            'name': dialog.user.name,
            'photo': dialog.user.photo
        }
        await sio.emit('user:join_operator', operator, room=data.room_id, namespace='/')
    await sio.emit('user:get_messages', messages, to=sid, namespace='/')

@sio.on('user:information_schema', namespace='/')
@validate_data(schema=InformationSchema)
async def information_schema(sid, data, db: Session = next(get_db())):
    """Получает стороннюю информацию"""
    if 'user_hash' in data.information:
        dialog = db.query(Dialog).filter(
            Dialog.information['user_hash'].astext.cast(String) == data.information['user_hash']
        ).scalar()
        if dialog is None:
            return
        await sio.emit('user:get_id_chat', {'room_id': str(dialog.id)}, to=sid)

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
        new_dialog = Dialog(channel_id=channel.id, information=data.information)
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
        await sio.emit('user:message', msg, to=sid, namespace='/')
        return
    
    
    new_message = Message(text=data.text, dialog_id=uuid, file=data.file)
    dialog = db.query(Dialog).filter(Dialog.id == uuid).one()
    dialog.notification = dialog.notification + 1
    dialog.is_closed = False
    dialog.updated = datetime.now()
    db.add(new_message)
    db.commit()
    db.flush()
    msg = MessageSchema.from_orm(new_message).dict()
    msg['id'] = str(msg['id'])
    msg['created'] = msg['created'].strftime('%Y-%m-%dT%H:%M:%S.%f')

    await sio.emit('admin:update_dialogs', namespace='/admin')
    await sio.emit('admin:message', data=msg, room=str(uuid), namespace='/admin')
    await sio.emit('user:message', data=msg, to=sid, namespace='/')
    

@sio.event(namespace='/')
async def disconnect(sid):
    print('disconnect ', sid)

