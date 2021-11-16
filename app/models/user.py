import uuid

from datetime import datetime
from sqlalchemy import Boolean, Integer, String, DateTime, ForeignKey, Table
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql.schema import Column

from app.db.base_class import Base


m2m_table = Table('owners_channel', Base.metadata,
    Column('user', ForeignKey('user.id')),
    Column('channel', ForeignKey('channel.id'))    
)


class User(Base):
    """Модель пользователей"""

    __tablename__ = 'user'

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)

    email = Column(String, unique=True, index=True)
    password = Column(String)

    name = Column(String)
    surname = Column(String)
    photo = Column(String, nullable=True)
    created = Column(DateTime, default=datetime.now())
    last_session = Column(DateTime, nullable=True)

    refresh_token = Column(UUID(as_uuid=True), unique=True, default=uuid.uuid4)
    expires_in = Column(DateTime, nullable=True)

    is_admin = Column(Boolean, default=False)
    is_superuser = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    is_test_field = Column(Boolean, default=True)
    
    channels = relationship('app.models.channel.Channel', secondary=m2m_table, back_populates='users')