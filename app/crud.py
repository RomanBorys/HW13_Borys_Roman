from sqlalchemy.orm import Session
from datetime import date, timedelta
import uuid

from . import models
from .models import User
from .auth import get_password_hash


def create_contact(db: Session, contact, user_email: str):
    """
    Create a new contact for the authenticated user.
    """
    user = db.query(models.User).filter(
        models.User.email == user_email
    ).first()

    db_contact = models.Contact(
        **contact.model_dump(),
        owner_id=user.id
    )

    db.add(db_contact)
    db.commit()
    db.refresh(db_contact)
    return db_contact


def get_contacts(db: Session, search: str, user_email: str):
    """
    Return all contacts belonging to current user.
    """
    user = db.query(models.User).filter(
        models.User.email == user_email
    ).first()

    query = db.query(models.Contact).filter(
        models.Contact.owner_id == user.id
    )

    if search:
        query = query.filter(
            (models.Contact.first_name.contains(search)) |
            (models.Contact.last_name.contains(search)) |
            (models.Contact.email.contains(search))
        )

    return query.all()


def get_contact(db: Session, contact_id: int, user_email: str):
    """
    Get contact by ID.
    """
    user = db.query(models.User).filter(
        models.User.email == user_email
    ).first()

    return db.query(models.Contact).filter(
        models.Contact.id == contact_id,
        models.Contact.owner_id == user.id
    ).first()


def update_contact(db: Session, contact_id: int, contact, user_email: str):
    """
    Update contact.
    """
    db_contact = get_contact(db, contact_id, user_email)

    if not db_contact:
        return None

    for key, value in contact.model_dump(exclude_unset=True).items():
        setattr(db_contact, key, value)

    db.commit()
    db.refresh(db_contact)
    return db_contact


def delete_contact(db: Session, contact_id: int, user_email: str):
    """
    Delete contact.
    """
    db_contact = get_contact(db, contact_id, user_email)

    if not db_contact:
        return None

    db.delete(db_contact)
    db.commit()
    return db_contact


def get_upcoming_birthdays(db: Session, user_email: str):
    user = db.query(models.User).filter(
        models.User.email == user_email
    ).first()

    if not user:
        return []

    today = date.today()
    in_7_days = today + timedelta(days=7)

    contacts = db.query(models.Contact).filter(
        models.Contact.owner_id == user.id
    ).all()

    result = []

    for contact in contacts:
        if not contact.birthday:
            continue

        try:
            birthday = contact.birthday.replace(year=today.year)
        except ValueError:
            birthday = date(today.year, 3, 1)

        if today <= birthday <= in_7_days:
            result.append(contact)

    return result


def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(
        models.User.email == email
    ).first()


def create_user(db: Session, user):
    """
    Create new user with hashed password.
    """
    hashed_password = get_password_hash(user.password)
    verification_token = str(uuid.uuid4())

    db_user = User(
        email=user.email,
        password=hashed_password,
        verification_token=verification_token,
        role="user"
    )

    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    print(
        f"Verify email: http://127.0.0.1:8000/auth/verify/{verification_token}"
    )

    return db_user

def forgot_password(db: Session, email: str):
    user = get_user_by_email(db, email)

    if not user:
        return None

    token = str(uuid.uuid4())
    user.reset_token = token

    db.commit()

    print(f"Reset link: http://127.0.0.1:8000/auth/reset-password/{token}")

    return True

def create_reset_token(db: Session, email: str):
    user = db.query(models.User).filter(models.User.email == email).first()

    if not user:
        return None

    token = str(uuid.uuid4())
    user.reset_token = token

    db.commit()

    print(f"RESET LINK: http://127.0.0.1:8000/auth/reset/{token}")

    return token

def reset_password(db: Session, token: str, new_password: str):
    user = db.query(models.User).filter(models.User.reset_token == token).first()

    if not user:
        return None

    user.password = get_password_hash(new_password)
    user.reset_token = None

    db.commit()

    return user