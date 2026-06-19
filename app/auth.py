import os
from datetime import datetime, timedelta
import token
from jose import jwt, JWTError
from passlib.context import CryptContext
from app.dependencies import get_db
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from dotenv import load_dotenv
import json
from fastapi import HTTPException, Depends
from jose import jwt, JWTError

from .redis_client import redis_client
from . import models
from .database import SessionLocal
from .database import get_db
from sqlalchemy.orm import Session

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30))

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def verify_password(plain, hashed):
    return pwd_context.verify(plain, hashed)


def get_password_hash(password):
    return pwd_context.hash(password)


def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({
        "exp": expire,
        "sub": data.get("sub")  
    })

    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        cached_user = redis_client.get(token)

        if cached_user:
            return cached_user

        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("sub")

        if email is None:
            raise HTTPException(status_code=401, detail="Invalid token")

        redis_client.set(token, email, ex=3600)

        return email

    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

    
def get_current_admin(
    user_email: str = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    db_user = db.query(models.User).filter(models.User.email == user_email).first()

    if not db_user or db_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admins only")

    return db_user