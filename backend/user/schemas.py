"""Shapes of requests and replies."""

from typing import Annotated, Literal

from pydantic import BaseModel, EmailStr, Field, SecretStr, StringConstraints

Email = Annotated[EmailStr, Field(max_length=254)]
Password = Annotated[SecretStr, Field(max_length=128)]
NewPassword = Annotated[SecretStr, Field(min_length=10, max_length=128)]
# Control characters are refused, because PostgreSQL cannot store all of them.
Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100, pattern=r"^[^\x00-\x1f]+$")
]


class RegisterRequest(BaseModel):
    email: Email
    password: NewPassword
    name: Name
    accept_privacy: Literal[True]


class LoginRequest(BaseModel):
    email: Email
    password: Password


class DeleteAccountRequest(BaseModel):
    password: Password


class LoginReply(BaseModel):
    access_token: str
    name: str


class UserReply(BaseModel):
    email: str
    name: str
