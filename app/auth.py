# app/auth.py
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from .config import settings
from .utils import verify_bcrypt_password
from firebase_admin import auth as firebase_auth
from .firestore_client import create_user_doc

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

class LoginRequest(BaseModel):
    email: str
    password: str

@router.post("/login")
def login(req: LoginRequest):
    """
    Admin login endpoint. If credentials match ADMIN_EMAIL + ADMIN_PASSWORD_HASH,
    we ensure a Firebase user exists for that email, set custom claim admin=true,
    and mint a Firebase custom token which client should exchange via signInWithCustomToken.
    If credentials don't match, returns {"ok": false, "reason": "not_admin"} and the client should fallback
    to standard Firebase email/password sign-in.
    """
    admin_email = settings.ADMIN_EMAIL
    if not admin_email:
        print("[Admin Login] ADMIN_EMAIL not configured")
        raise HTTPException(status_code=500, detail="Admin email not configured on server")
    
    if req.email.lower() == admin_email.lower():
        if not settings.ADMIN_PASSWORD_HASH:
            print("[Admin Login] ADMIN_PASSWORD_HASH not configured")
            raise HTTPException(status_code=500, detail="Admin password not configured on server")
        if verify_bcrypt_password(req.password, settings.ADMIN_PASSWORD_HASH):
            # Create Firebase user if not exists
            try:
                user = firebase_auth.get_user_by_email(req.email)
                uid = user.uid
                print(f"[Admin Login] Firebase user found: {uid}")
            except firebase_auth.UserNotFoundError:
                print(f"[Admin Login] Creating new Firebase user for {req.email}")
                user = firebase_auth.create_user(email=req.email, password=req.password)
                uid = user.uid
                # create user doc
                create_user_doc(uid, req.email, display_name="Admin")
            # Set custom claim admin=true
            firebase_auth.set_custom_user_claims(uid, {"admin": True})
            print(f"[Admin Login] Set admin claim for {uid}")
            # Mint custom token
            custom_token = firebase_auth.create_custom_token(uid).decode("utf-8")
            print(f"[Admin Login] Success for {req.email}")
            return {"ok": True, "customToken": custom_token}
        else:
            print(f"[Admin Login] Password mismatch for {req.email}")
            return {"ok": False, "reason": "not_admin"}
    else:
        print(f"[Admin Login] Email mismatch: {req.email} != {admin_email}")
        return {"ok": False, "reason": "not_admin"}
