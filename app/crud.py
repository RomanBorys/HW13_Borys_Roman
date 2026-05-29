from sqlalchemy.orm import Session
from datetime import date, timedelta

from . import models, schemas
from .auth import get_password_hash


# ---------------- CONTACTS ----------------

def create_contact(db: Session, contact, user_email: str):
    user = db.query(models.User).filter(models.User.email == user_email).first()

    db_contact = models.Contact(
        **contact.model_dump(),
        owner_id=user.id
    )

    db.add(db_contact)
    db.commit()
    db.refresh(db_contact)
    return db_contact


def get_contacts(db: Session, search: str, user_email: str):
    user = db.query(models.User).filter(models.User.email == user_email).first()

    query = db.query(models.Contact).filter(models.Contact.owner_id == user.id)

    if search:
        query = query.filter(
            (models.Contact.first_name.contains(search)) |
            (models.Contact.last_name.contains(search)) |
            (models.Contact.email.contains(search))
        )

    return query.all()


def get_contact(db: Session, contact_id: int, user_email: str):
    user = db.query(models.User).filter(models.User.email == user_email).first()

    return db.query(models.Contact).filter(
        models.Contact.id == contact_id,
        models.Contact.owner_id == user.id
    ).first()


def update_contact(db: Session, contact_id: int, contact, user_email: str):
    db_contact = get_contact(db, contact_id, user_email)

    if not db_contact:
        return None

    for key, value in contact.model_dump(exclude_unset=True).items():
        setattr(db_contact, key, value)

    db.commit()
    db.refresh(db_contact)
    return db_contact


def delete_contact(db: Session, contact_id: int, user_email: str):
    db_contact = get_contact(db, contact_id, user_email)

    if not db_contact:
        return None

    db.delete(db_contact)
    db.commit()
    return db_contact


def get_upcoming_birthdays(db: Session, user_email: str):
    user = db.query(models.User).filter(models.User.email == user_email).first()

    today = date.today()
    in_7_days = today + timedelta(days=7)

    contacts = db.query(models.Contact).filter(models.Contact.owner_id == user.id).all()

    result = []
    for c in contacts:
        bday = c.birthday.replace(year=today.year)
        if today <= bday <= in_7_days:
            result.append(c)

    return result


# ---------------- USERS ----------------

def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(models.User.email == email).first()


def create_user(db: Session, user):
    hashed = get_password_hash(user.password)

    db_user = models.User(
        email=user.email,
        password=hashed,
        is_verified=False
    )

    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    return db_user