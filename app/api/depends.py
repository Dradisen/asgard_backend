import uuid
import jwt

from typing import Optional, Generator
from datetime import datetime, timedelta

from fastapi.security import OAuth2PasswordBearer
from fastapi import HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from sqlalchemy.orm.session import Session

from passlib.context import CryptContext

from app.db.session import SessionLocal

from app.models.user import User

def get_db() -> Generator:
    try:
        db = SessionLocal()
        yield db
    finally:
        db.close()


class AuthHandler:
    security = HTTPBearer()
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")
    db: Session = next(get_db())

    SECRET_KEY = "09d25e094faa6ca2556c818166a7a9563b93f7099f6f0f4caa6cf63b88e8d3e7"
    ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES = 30

    @classmethod
    def verify_password(cls, plain_password, hashed_password):
        return cls.pwd_context.verify(plain_password, hashed_password)

    @classmethod
    def get_password_hash(cls, password):
        return cls.pwd_context.hash(password)

    @classmethod
    def authenticate_user(cls, db: Session, user: dict, password: str):
        exist_user = db.query(User).filter(User.email == user.email).first()
    
        if exist_user is None:
            return False
        if not cls.verify_password(password, exist_user.password):
            return False
        return exist_user

    @classmethod
    def create_refresh_token(cls, db: Session, user: dict):
        usr = db.query(User).filter(User.email == user.email).scalar()
        usr.expires_in = datetime.now() + timedelta(days=7)
        refresh_token = uuid.uuid4()
        usr.refresh_token = refresh_token
        db.commit()
        return refresh_token

    @classmethod
    def encode_token(cls, data: dict, expires_delta: Optional[timedelta] = None):
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=15)
        to_encode.update({"exp": expire})
        return jwt.encode(to_encode, cls.SECRET_KEY, algorithm=cls.ALGORITHM)


    @classmethod
    def decode_token(cls, token):
        try:
            payload = jwt.decode(token, cls.SECRET_KEY, algorithms=[cls.ALGORITHM])
            return payload['sub']
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail='token has expired')
        except jwt.InvalidTokenError:
            raise HTTPException(status_code=401, detail='invalid token')

    @classmethod
    def auth_wrapper(cls, auth: HTTPAuthorizationCredentials = Security(security)):
        email = cls.decode_token(auth.credentials)
        usr = cls.db.query(User).filter(User.email == email).scalar()
        if usr is None:
            raise HTTPException(status_code=401, detail='user not exist')
        elif not usr.is_active:
            raise HTTPException(status_code=401, detail='user not active')
        else:
            return usr
