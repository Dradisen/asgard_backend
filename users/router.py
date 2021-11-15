from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Query
from sqlalchemy.orm.session import Session
from typing import List, Optional

from starlette.responses import Response
from .schemas import ChangePassword, CreateUser, UpdateUser, User as UserSerializer
from .models import User as UserModel
from .service import UserService


from core.settings import get_db
from core.auth import AuthHandler
from settings.variables import Settings

router = APIRouter(prefix='/users', tags=['user'])


@router.get('/self', response_model=UserSerializer)
def self_user(db: Session = Depends(get_db), username = Depends(AuthHandler.auth_wrapper)):
    return username

@router.patch('/self', response_model=UserSerializer)
def update_self_user(user: UpdateUser, db: Session = Depends(get_db), username = Depends(AuthHandler.auth_wrapper)):
    db.query(UserModel).filter(UserModel.id == username.id).update(user.dict(exclude_unset=True))
    db.commit()
    return db.query(UserModel).filter(UserModel.id == username.id).scalar()

@router.post('/change-password', description='Изменение пароля')
def change_password(passwd: ChangePassword, db: Session = Depends(get_db), username = Depends(AuthHandler.auth_wrapper)):
    is_auth = AuthHandler.verify_password(passwd.old_password, username.password)
    if not is_auth:
        return Response('uncorrect', 400)
    usr = db.query(UserModel).filter(UserModel.id == username.id).one()
    usr.password = AuthHandler.get_password_hash(passwd.new_password)
    db.commit()
    return 'пароль успешно применён'

@router.post('/upload-photo', description='Обновление фото пользователя')
def upload_photo(file: UploadFile = File(...), db: Session = Depends(get_db), username = Depends(AuthHandler.auth_wrapper)):
    import os
    setting = Settings()
    abs_path = os.path.join(os.path.dirname(setting.base_dir), 'media', str(username.id))
    os.makedirs(abs_path, exist_ok=True)
    file_location = os.path.join(abs_path, file.filename)
    relative_path = os.path.join('media', str(username.id), file.filename)
    with open(file_location, 'wb+') as file_object:
        file_object.write(file.file.read())
    usr = db.query(UserModel).filter(UserModel.id == username.id).scalar()
    if usr is not None:
        usr.photo = relative_path
        db.commit()
    return {"filename": relative_path}


@router.post('/{id}/add-superuser', description='Добавление пользователя в суперюзеры')
def add_superuser(id: int, db: Session = Depends(get_db), username = Depends(AuthHandler.auth_wrapper)):
    usr = db.query(UserModel).filter(UserModel.id == username.id, UserModel.is_admin == True).scalar()
    if usr is None:
        raise HTTPException(403, 'Доступ запрещён')
    usr = db.query(UserModel).filter(UserModel.id == id).scalar()
    if usr is None:
        raise HTTPException(400, 'Пользователь не найден')
    usr.is_superuser = True
    db.commit()
    return 'Пользователь назначен суперпользователем'


@router.post('/{id}/remove-superuser', description='Удаление пользователя из суперюзера')
def add_superuser(id: int, db: Session = Depends(get_db), username = Depends(AuthHandler.auth_wrapper)):
    if not username.is_admin:
        raise HTTPException(403, 'Доступ запрещён')
    usr = db.query(UserModel).filter(UserModel.id == id).scalar()
    if usr is None:
        raise HTTPException(400, 'Пользователь не найден')
    usr.is_superuser = False
    db.commit()
    return 'Привилегии пользователя убраны'

@router.post('/{id}/active', description='Делает пользователя в системе активным')
def activeuser(id: int, db: Session = Depends(get_db), username = Depends(AuthHandler.auth_wrapper)):
    usr = db.query(UserModel).filter(UserModel.id == username.id, UserModel.is_admin == True).scalar()
    if usr is None:
        raise HTTPException(403, 'Доступ запрещён')
    usr = db.query(UserModel).filter(UserModel.id == id).scalar()
    if usr is None:
        raise HTTPException(400, 'Пользователь не найден')
    usr.is_active = True
    db.commit()
    return 'Пользователь активен'


@router.post('/{id}/unactive', description='Делает пользователя в системе неактивным')
def unactive_user(id: int, db: Session = Depends(get_db), username = Depends(AuthHandler.auth_wrapper)):
    if not username.is_admin:
        raise HTTPException(403, 'Доступ запрещён')
    usr = db.query(UserModel).filter(UserModel.id == id).scalar()
    if usr is None:
        raise HTTPException(400, 'Пользователь не найден')
    usr.is_active = False
    db.commit()
    return 'Пользователь неактивен'


@router.post('/remove-photo', description='Удаление фото пользователя')
def delete_photo(db: Session = Depends(get_db), username = Depends(AuthHandler.auth_wrapper)):
    import os
    setting = Settings()
    abs_path = os.path.join(os.path.dirname(setting.base_dir))
    usr = db.query(UserModel).filter(UserModel.id == username.id).scalar()
    if usr.photo is None:
        raise HTTPException(400, 'файл не существует')
    file = os.path.join(abs_path, usr.photo)
    if usr is not None and os.path.exists(file):
        usr.photo = None
        db.commit()
        return 'Файл удалён'
    raise HTTPException(400, 'файл не существует')


@router.patch('/{id}', response_model=UserSerializer)
def update_user(id: int, user: UpdateUser, db: Session = Depends(get_db), email = Depends(AuthHandler.auth_wrapper)):
    db.query(UserModel).filter(UserModel.id == id).update(user.dict(exclude_unset=True))
    db.commit()
    result = db.query(UserModel).filter(UserModel.id == id).scalar()
    return result


@router.delete('/{id}')
def delete_user(id: int, db: Session = Depends(get_db), username = Depends(AuthHandler.auth_wrapper)):
    if username.is_admin:
        db.query(UserModel).filter(UserModel.id == id).delete()
        return 'Пользователь удалён'
    return Response('permission denied', 403)


@router.get('/{id}', response_model=UserSerializer)
def get_user(id: int, db: Session = Depends(get_db), username = Depends(AuthHandler.auth_wrapper)):
    usr = db.query(UserModel).filter(UserModel.id == id).scalar()
    if username.is_admin:
        return usr
    elif username.is_superuser and usr.is_superuser:
        if username.id == usr.id:
            return usr
        raise HTTPException(status_code=403, detail='доступы запрещены')
    return usr


@router.get('', response_model=List[UserSerializer])
def list_users(
    db: Session = Depends(get_db), 
    username = Depends(AuthHandler.auth_wrapper),
    superusers: Optional[bool] = None
):
    if username.is_admin:
        return db.query(UserModel).all()
    return db.query(UserModel).filter(~UserModel.is_admin == True).all()

@router.put('')
def create_user(user: CreateUser, db: Session = Depends(get_db), username = Depends(AuthHandler.auth_wrapper)):
    exist_user = db.query(UserModel.email).filter(UserModel.email == user.email).first()
    if exist_user is None:
        user.password = AuthHandler.get_password_hash(user.password)
        new_user = UserModel(**user.dict())
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        return new_user
    return 'user not exist'