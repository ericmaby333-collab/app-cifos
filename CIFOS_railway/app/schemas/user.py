from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


class UserBase(BaseModel):
    email: EmailStr
    first_name: str = Field(..., min_length=1)
    last_name: str = Field(..., min_length=1)
    phone: Optional[str] = None

    # Champs Académiques
    current_class: Optional[str] = None
    school_name: Optional[str] = None
    target_country: Optional[str] = None

    # Champs Parents
    parent_lastname: Optional[str] = None
    parent_firstname: Optional[str] = None
    parent_phone: Optional[str] = None
    parent_profession: Optional[str] = None
    parent_email: Optional[EmailStr] = None


class UserCreate(UserBase):
    password: str = Field(..., min_length=6)


class UserUpdate(UserBase):
    # Tous les champs sont optionnels pour la mise à jour partielle
    email: Optional[EmailStr] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None

    class Config:
        extra = "forbid"


class UserResponse(UserBase):
    id: str
    role: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
