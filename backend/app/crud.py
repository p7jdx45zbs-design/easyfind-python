from sqlalchemy.orm import Session
from . import models
from typing import Optional
import os

def get_user_by_credentials(db: Session, student_id: str, password: str) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.student_id == student_id, models.User.password == password).first()

def create_item(db: Session, title: str, description: str, category: str, status: str = "lost"):
    item = models.Item(title=title, description=description, category=category, status=status)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item

def add_image(db: Session, item_id: int, filename: str, phash: str = None):
    img = models.Image(item_id=item_id, filename=filename, phash=phash)
    db.add(img)
    db.commit()
    db.refresh(img)
    return img

def get_all_images(db: Session):
    return db.query(models.Image).all()

def get_item_with_images(db: Session, item_id: int):
    return db.query(models.Item).filter(models.Item.id == item_id).first()
