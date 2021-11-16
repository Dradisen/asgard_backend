import uuid
from datetime import timedelta, datetime

from fastapi import APIRouter, Depends, HTTPException

from sqlalchemy.orm.session import Session

from app.schemas.user import LoginUser
from app.schemas.token import RefreshToken
from app.api.depends import AuthHandler, get_db
from app.models.user import User

router = APIRouter()


@router.post('/api/login')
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


@router.post('/api/refresh')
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