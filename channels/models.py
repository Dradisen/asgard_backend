from datetime import datetime
from sqlalchemy import Boolean, Integer, String, DateTime
from sqlalchemy.orm import relationship, registry
from sqlalchemy.sql.schema import Column, ForeignKey, Table

from core.models import Base
from users.models import m2m_table



class Channel(Base):
    """Модель каналов"""

    __tablename__ = 'channel'

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String)
    site = Column(String, unique=True, index=True)

    color_background = Column(String, nullable=True)
    color_client = Column(String, nullable=True)
    color_operator = Column(String, nullable=True)

    users = relationship('users.models.User', secondary=m2m_table, back_populates='channels', lazy=False)
    # dialogs = relationship('channels.models.Channel', back_populates='channels')