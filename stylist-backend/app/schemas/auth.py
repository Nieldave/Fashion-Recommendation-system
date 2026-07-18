from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr = Field(examples=["user@example.com"])
    password: str = Field(min_length=8, examples=["a-strong-password"])

    model_config = {
        "json_schema_extra": {"example": {"email": "user@example.com", "password": "a-strong-password"}}
    }


class LoginRequest(BaseModel):
    email: EmailStr = Field(examples=["user@example.com"])
    password: str = Field(examples=["a-strong-password"])

    model_config = {
        "json_schema_extra": {"example": {"email": "user@example.com", "password": "a-strong-password"}}
    }


class GoogleLoginRequest(BaseModel):
    id_token: str = Field(description="The ID token Google returns to your frontend's Google Sign-In button")


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

    model_config = {
        "json_schema_extra": {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer",
            }
        }
    }


class UserOut(BaseModel):
    id: str
    email: EmailStr
    is_admin: bool

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {"id": "3fae7b1e-8c2d-4e9a-9b1a-1234567890ab", "email": "user@example.com", "is_admin": False}
        },
    }
