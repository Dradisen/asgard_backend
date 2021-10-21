import uuid
from datetime import datetime
from sqlalchemy import Integer, String, DateTime
from sqlalchemy.sql.schema import Column, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql.sqltypes import Boolean
from core.models import Base


class Dialog(Base):
    """Модель диалогов чата"""

    __tablename__ = 'dialog'

    id = Column(UUID(as_uuid=True), primary_key=True, unique=True, default=uuid.uuid4)
    created = Column(DateTime, default=datetime.now())
    notification = Column(Integer, default=1)
    is_closed = Column(Boolean, default=False)

    user_id = Column(Integer, ForeignKey('user.id', ondelete='SET NULL'), nullable=True)
    channel_id = Column(Integer, ForeignKey('channel.id', ondelete='CASCADE'))


class Message(Base):
    """Модель сообщений чата"""

    __tablename__ = 'message'

    id = Column(UUID(as_uuid=True), primary_key=True, unique=True, default=uuid.uuid4)
    created = Column(DateTime, default=datetime.now())
    updated = Column(DateTime, nullable=True)
    text = Column(String)

    dialog_id = Column(UUID(as_uuid=True), ForeignKey('dialog.id', ondelete='CASCADE'), nullable=False)