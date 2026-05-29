from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm

from . import crud, models, schemas
from .database import engine
from .dependencies import get_db
from .auth import verify_password, create_access_token, get_current_user

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



@app.post("/contacts", response_model=schemas.ContactResponse)
def create_contact(contact: schemas.ContactCreate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return crud.create_contact(db, contact, user)


@app.get("/contacts", response_model=list[schemas.ContactResponse])
def get_contacts(search: str = None, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return crud.get_contacts(db, search, user)


@app.get("/contacts/{contact_id}", response_model=schemas.ContactResponse)
def get_contact(contact_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    contact = crud.get_contact(db, contact_id, user)
    if not contact:
        raise HTTPException(404, "Not found")
    return contact


@app.put("/contacts/{contact_id}", response_model=schemas.ContactResponse)
def update_contact(contact_id: int, contact: schemas.ContactUpdate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    updated = crud.update_contact(db, contact_id, contact, user)
    if not updated:
        raise HTTPException(404, "Not found")
    return updated


@app.delete("/contacts/{contact_id}")
def delete_contact(contact_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    deleted = crud.delete_contact(db, contact_id, user)
    if not deleted:
        raise HTTPException(404, "Not found")
    return {"message": "deleted"}


@app.get("/contacts/birthdays/upcoming", response_model=list[schemas.ContactResponse])
def birthdays(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return crud.get_upcoming_birthdays(db, user)



@app.post("/auth/register", response_model=schemas.UserResponse, status_code=201)
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):

    existing = crud.get_user_by_email(db, user.email)
    if existing:
        raise HTTPException(409, "User exists")

    return crud.create_user(db, user)


@app.post("/auth/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):

    user = crud.get_user_by_email(db, form.username)

    if not user:
        raise HTTPException(401, "Invalid email")

    if not verify_password(form.password, user.password):
        raise HTTPException(401, "Invalid password")

    token = create_access_token({"sub": user.email})

    return {
        "access_token": token,
        "token_type": "bearer"
    }



@app.get("/users/me")
def me(user=Depends(get_current_user)):
    return {"email": user}