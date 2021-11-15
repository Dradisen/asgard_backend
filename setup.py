import argparse

from sqlalchemy.orm.session import Session

from users.models import User
from core.settings import get_db
from core.auth import AuthHandler

def get_options():
    parser = argparse.ArgumentParser(
        description='Настройки инициализации проекта',
        formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument('-e', dest='email', type=str, help='имя суперпользователя')
    parser.add_argument(
        '-p', dest='password', type=str,
        help='папка для сохранения результата; по умолчанию папка исходного файла')
    options = parser.parse_args()
    return options.email, options.password

def validate_options(email, password):
    if not email:
        return False, 'Ошибка: Пропущен email пользователя'
    if not password:
        return False, 'Ошибка: Не указан пароль'
    if len(password) <= 6:
        return False, 'Ошибка: Пароль слишком короткий'
    return True, None

if __name__ == '__main__':
    email, password = get_options()
    is_valid, error = validate_options(email, password)
    if not is_valid:
        print(error)
    else:
        db: Session = next(get_db())
        usr = db.query(User).filter(User.email == email).scalar()
        if usr is None:
            hashed_password = AuthHandler.get_password_hash(password)
            
            db.add(User(email=email, password=hashed_password, is_admin=True, is_superuser=True))
            db.commit()
            db.flush()
            print('Пользователь успешно добавлен')
        else:
            print('Пользователь уже существует')
