from fastapi import FastAPI, Depends, HTTPException, Request, UploadFile, File
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.responses import JSONResponse

import cloudinary.uploader

from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from . import crud, models, schemas
from .database import engine
from .dependencies import get_db
from .auth import verify_password, create_access_token, get_current_user
from .cloudinary_config import *

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

# ---------------- RATE LIMIT ----------------
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={"detail": "Too many requests"}
    )

app.add_middleware(SlowAPIMiddleware)

# ---------------- CORS ----------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------- CONTACTS ----------------
@app.post("/contacts", response_model=schemas.ContactResponse, status_code=201)
def create_contact(
    contact: schemas.ContactCreate,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    return crud.create_contact(db, contact, user)


@app.get("/contacts", response_model=list[schemas.ContactResponse])
def get_contacts(
    search: str = None,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    return crud.get_contacts(db, search, user)


@app.get("/contacts/{contact_id}", response_model=schemas.ContactResponse)
def get_contact(
    contact_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    contact = crud.get_contact(db, contact_id, user)
    if not contact:
        raise HTTPException(status_code=404, detail="Not found")
    return contact


@app.put("/contacts/{contact_id}", response_model=schemas.ContactResponse)
def update_contact(
    contact_id: int,
    contact: schemas.ContactUpdate,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    updated = crud.update_contact(db, contact_id, contact, user)
    if not updated:
        raise HTTPException(status_code=404, detail="Not found")
    return updated


@app.delete("/contacts/{contact_id}")
def delete_contact(
    contact_id: int,
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    deleted = crud.delete_contact(db, contact_id, user)
    if not deleted:
        raise HTTPException(status_code=404, detail="Not found")
    return {"message": "deleted"}


@app.get("/contacts/birthdays/upcoming", response_model=list[schemas.ContactResponse])
def birthdays(
    db: Session = Depends(get_db),
    user=Depends(get_current_user)
):
    return crud.get_upcoming_birthdays(db, user)


# ---------------- AUTH ----------------
@app.post("/auth/register", response_model=schemas.UserResponse, status_code=201)
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    existing = crud.get_user_by_email(db, user.email)
    if existing:
        raise HTTPException(status_code=409, detail="User exists")

    return crud.create_user(db, user)


@app.post("/auth/login")
def login(
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    user = crud.get_user_by_email(db, form.username)

    if not user:
        raise HTTPException(status_code=401, detail="Invalid email")

    if not verify_password(form.password, user.password):
        raise HTTPException(status_code=401, detail="Invalid password")

    if not user.is_verified:
        raise HTTPException(status_code=401, detail="Email not verified")

    token = create_access_token({"sub": user.email})

    return {
        "access_token": token,
        "token_type": "bearer"
    }


@app.get("/auth/verify/{token}")
def verify_email(token: str, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(
        models.User.verification_token == token
    ).first()

    if not user:
        raise HTTPException(status_code=400, detail="Invalid token")

    user.is_verified = True
    user.verification_token = None
    db.commit()

    return {"message": "Email verified"}


# ---------------- ME ----------------
@app.get("/me")
@limiter.limit("5/minute")
def me(
    request: Request,   # ⚠️ ОБОВ'ЯЗКОВО для slowapi
    user=Depends(get_current_user)
):
    return {
        "email": user.email
    }


# ---------------- AVATAR ----------------
@app.post("/upload-avatar", status_code=201)
def upload_avatar(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user_email=Depends(get_current_user)
):
    user = crud.get_user_by_email(db, user_email)

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if not user.is_verified:
        raise HTTPException(status_code=401, detail="Email not verified")

    result = cloudinary.uploader.upload(file.file)

    user.avatar = result["secure_url"]
    db.commit()

    return {"avatar_url": user.avatar}