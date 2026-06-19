from sqlalchemy import Column, Integer, String, Date, Boolean, ForeignKey
from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    email = Column(String, unique=True, index=True)

    password = Column(String)

    is_verified = Column(Boolean, default=False)

    avatar = Column(String, nullable=True)

    verification_token = Column(String, nullable=True)
    
    role = Column(String, default="user")
    
    reset_token = Column(String, nullable=True)


class Contact(Base):
    __tablename__ = "contacts"

    id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String)
    last_name = Column(String)
    email = Column(String)
    phone = Column(String)
    birthday = Column(Date)
    extra_data = Column(String, nullable=True)

    owner_id = Column(Integer, ForeignKey("users.id"))
