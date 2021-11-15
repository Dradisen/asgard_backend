import uuid
from datetime import datetime
from sqlalchemy import Integer, String, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql.expression import null
from sqlalchemy.sql.schema import Column, ForeignKey, Sequence
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql.sqltypes import Boolean
from core.models import Base


class Dialog(Base):
    """Модель диалогов чата"""

    __tablename__ = 'dialog'

    number_id_seq = Sequence('dialog_number_seq', metadata=Base.metadata)

    id = Column(UUID(as_uuid=True), primary_key=True, unique=True, default=uuid.uuid4)
    number_id = Column(Integer, number_id_seq, primary_key=True, autoincrement=True, server_default=number_id_seq.next_value())

    created = Column(DateTime, default=datetime.now())
    closed = Column(DateTime, nullable=True)
    
    notification = Column(Integer, default=1)
    is_closed = Column(Boolean, default=False)

    user_id = Column(Integer, ForeignKey('user.id', ondelete='SET NULL'), nullable=True)
    channel_id = Column(Integer, ForeignKey('channel.id', ondelete='CASCADE'))
    rating = Column(Integer, nullable=True)

    channel = relationship('channels.models.Channel', primaryjoin='dialogs.models.Dialog.channel_id == channels.models.Channel.id')
    user = relationship('users.models.User', lazy=False)
    messages = relationship('dialogs.models.Message')
    
class Message(Base):
    """Модель сообщений чата"""

    __tablename__ = 'message'

    id = Column(UUID(as_uuid=True), primary_key=True, unique=True, default=uuid.uuid4)
    created = Column(DateTime, default=datetime.now())
    updated = Column(DateTime, nullable=True)
    text = Column(String)
    is_superuser = Column(Boolean, default=False)

    file = Column(String, nullable=True)

    user_id = Column(Integer, ForeignKey('user.id', ondelete='SET NULL'), nullable=True)
    user = relationship('users.models.User', lazy=False)
    dialog_id = Column(UUID(as_uuid=True), ForeignKey('dialog.id', ondelete='CASCADE'), nullable=False)