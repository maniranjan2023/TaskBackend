# app/utils.py
from fastapi import HTTPException, Header, Depends
from .config import settings
from firebase_admin import auth as firebase_auth
from typing import Optional
import bcrypt

async def require_api_key(x_api_key: Optional[str] = Header(None)):
    if x_api_key is None or x_api_key != settings.SERVER_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing server API key")
    return True

def verify_bcrypt_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())

def verify_firebase_token(id_token: str):
    try:
        decoded = firebase_auth.verify_id_token(id_token)
        return decoded
    except Exception as e:
        raise HTTPException(status_code=401, detail="Invalid Firebase ID token")
