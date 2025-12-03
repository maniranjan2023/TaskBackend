# app/admin_tools.py
from .firestore_client import update_product_doc, create_audit_entry, get_product_doc
from firebase_admin import auth as firebase_auth
from .config import settings
from typing import Dict

def enforce_admin(decoded_token: Dict):
    if not decoded_token.get("admin", False):
        raise PermissionError("Admin privileges required")

def approve_product(product_id: str, admin_uid: str, admin_email: str):
    prod = get_product_doc(product_id)
    if not prod:
        raise ValueError("Product not found")
    update_product_doc(product_id, {
        "status": "approved",
        "audit": {
            "lastAction": "approved",
            "byUid": admin_uid,
            "byEmail": admin_email,
            "reason": None,
            "at": firestore_field()
        },
        "updatedAt": firestore_field()
    })
    create_audit_entry({
        "productId": product_id,
        "action": "approved",
        "actorUid": admin_uid,
        "actorEmail": admin_email
    })

def reject_product(product_id: str, admin_uid: str, admin_email: str, reason: str):
    prod = get_product_doc(product_id)
    if not prod:
        raise ValueError("Product not found")
    update_product_doc(product_id, {
        "status": "rejected",
        "audit": {
            "lastAction": "rejected",
            "byUid": admin_uid,
            "byEmail": admin_email,
            "reason": reason,
            "at": firestore_field()
        },
        "updatedAt": firestore_field()
    })
    create_audit_entry({
        "productId": product_id,
        "action": "rejected",
        "actorUid": admin_uid,
        "actorEmail": admin_email,
        "reason": reason
    })

# Helper to produce firestore server timestamp sentinel
from google.cloud.firestore_v1 import SERVER_TIMESTAMP
def firestore_field():
    return SERVER_TIMESTAMP
