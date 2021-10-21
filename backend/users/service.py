from sqlalchemy.orm import Session


from . import schemas, models


class UserService:

    @classmethod
    def get(cls, db: Session, id: int):
        return db.query(models.User).filter(models.User.id == id).first()

    @classmethod
    def list(cls, db: Session):
        return db.query(models.User).all()
    
    @classmethod
    def create(cls, db: Session, user: schemas.CreateUser):
        print(user)
        return  

