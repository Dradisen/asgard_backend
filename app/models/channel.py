from sqlalchemy import  Integer, String
from sqlalchemy.orm import relationship
from sqlalchemy.sql.schema import Column

from app.db.base_class import Base

from .user import m2m_table


class Channel(Base):
    """Модель каналов"""

    __tablename__ = 'channel'

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String)
    site = Column(String, unique=True, index=True)

    color_background = Column(String, nullable=True)
    color_client = Column(String, nullable=True)
    color_operator = Column(String, nullable=True)

    users = relationship('app.models.user.User', secondary=m2m_table, back_populates='channels', lazy=False)
    # dialogs = relationship('channels.models.Channel', back_populates='channels')