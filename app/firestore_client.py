# app/firestore_client.py
import firebase_admin
from firebase_admin import credentials, auth, firestore
from .config import settings
from typing import Dict, Any
import os

# Initialize Firebase Admin SDK
_firestore_project_id = None
_firestore_cred_path = None

if not firebase_admin._apps:
    cred_path = settings.GOOGLE_APPLICATION_CREDENTIALS
    
    print(f"[Firestore] Initializing Firebase Admin...")
    print(f"[Firestore] GOOGLE_APPLICATION_CREDENTIALS: {cred_path}")
    
    # Check if GOOGLE_SERVICE_ACCOUNT_JSON was used (config.py creates temp file)
    # If so, cred_path should point to the temp file created by config.py
    if cred_path and os.path.exists(cred_path):
        # Use the file path (works for both local file and temp file from JSON string)
        print(f"[Firestore] Using credentials file: {cred_path}")
    else:
        print(f"[Firestore] Credentials file not found at: {cred_path}")
        # If not set or file doesn't exist, try to find the credentials file in the backend directory
        # This is for local development fallback
        backend_dir = Path(__file__).parent.parent
        json_files = list(backend_dir.glob("*.json"))
        # Filter out package.json and other non-credential files
        json_files = [f for f in json_files if 'package' not in f.name.lower() and 'tsconfig' not in f.name.lower() and 'jsconfig' not in f.name.lower()]
        if json_files:
            cred_path = str(json_files[0])
            print(f"[Firestore] Found fallback credentials file: {cred_path}")
    
    if not cred_path:
        raise RuntimeError(
            "Firebase credentials not configured. "
            "For local development: Set GOOGLE_APPLICATION_CREDENTIALS to file path. "
            "For Render: Set GOOGLE_SERVICE_ACCOUNT_JSON environment variable with JSON content."
        )
    
    if not os.path.exists(cred_path):
        # Check if GOOGLE_SERVICE_ACCOUNT_JSON is set
        if os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON"):
            raise RuntimeError(
                f"Firebase credentials file not found: {cred_path}\n"
                "GOOGLE_SERVICE_ACCOUNT_JSON is set but temp file was not created. "
                "Check Render logs for JSON parsing errors. "
                "Make sure the JSON is valid and properly formatted."
            )
        else:
            raise RuntimeError(
                f"Firebase credentials file not found: {cred_path}\n"
                "For Render deployment: Set GOOGLE_SERVICE_ACCOUNT_JSON environment variable with JSON content. "
                "The JSON will be automatically converted to a temp file."
            )
    
    # Get project_id from settings or read from credentials file
    project_id = settings.FIREBASE_PROJECT_ID
    if not project_id:
        # Try to read project_id from the credentials file
        import json
        try:
            with open(cred_path, 'r') as f:
                cred_data = json.load(f)
                project_id = cred_data.get('project_id')
        except Exception as e:
            raise RuntimeError(f"Failed to read credentials file: {e}")
    
    if not project_id:
        raise RuntimeError(
            "FIREBASE_PROJECT_ID not set. "
            "Set it in environment variables or ensure it's in the credentials JSON file."
        )
    
    # Store for error handling
    _firestore_project_id = project_id
    _firestore_cred_path = cred_path
    
    try:
        cred = credentials.Certificate(cred_path)
        firebase_admin.initialize_app(cred, {
            'projectId': project_id
        })
    except Exception as e:
        raise RuntimeError(f"Failed to initialize Firebase Admin: {e}. Check your credentials file.")
else:
    # If already initialized, get project_id from the app
    _firestore_project_id = settings.FIREBASE_PROJECT_ID or 'pelagic-river-440707-k8'
    _firestore_cred_path = settings.GOOGLE_APPLICATION_CREDENTIALS

# Initialize Firestore client lazily (only when needed)
_db_client = None

def _get_db():
    """Get or create Firestore client with error handling"""
    global _db_client
    if _db_client is None:
        try:
            # Use firestore client from initialized Firebase Admin app
            # This ensures it uses the credentials we've already configured
            _db_client = firestore.client()
        except Exception as e:
            error_msg = str(e)
            if "does not exist" in error_msg or "404" in error_msg:
                raise RuntimeError(
                    f"Firestore database not found for project '{_firestore_project_id}'. "
                    f"Please create a Firestore database in Native mode at: "
                    f"https://console.cloud.google.com/firestore/create?project={_firestore_project_id}"
                )
            elif "default credentials were not found" in error_msg.lower() or "adc" in error_msg.lower():
                raise RuntimeError(
                    f"Firebase Admin SDK not properly initialized. "
                    f"Credentials file should be at: {_firestore_cred_path}. "
                    f"Make sure GOOGLE_SERVICE_ACCOUNT_JSON is set in your .env file."
                )
            elif "403" in error_msg or "permissions" in error_msg.lower() or "insufficient" in error_msg.lower():
                # Read service account email from credentials
                import json
                service_account_email = None
                try:
                    if _firestore_cred_path and os.path.exists(_firestore_cred_path):
                        with open(_firestore_cred_path, 'r') as f:
                            cred_data = json.load(f)
                            service_account_email = cred_data.get('client_email')
                except:
                    pass
                
                error_detail = f"Service account '{service_account_email}' needs Firestore permissions. "
                error_detail += f"Grant 'Cloud Datastore User' role at: "
                error_detail += f"https://console.cloud.google.com/iam-admin/iam?project={_firestore_project_id}"
                raise RuntimeError(error_detail)
            raise
    return _db_client

# For backward compatibility, create db property
class _DBProxy:
    def __getattr__(self, name):
        return getattr(_get_db(), name)

db = _DBProxy()

# Firestore helpers
def create_user_doc(uid: str, email: str, display_name: str = None):
    doc_ref = db.collection("users").document(uid)
    data = {
        "email": email,
        "displayName": display_name or "",
        "roles": {"admin": False},
        "createdAt": firestore.SERVER_TIMESTAMP
    }
    doc_ref.set(data, merge=True)

def write_product_doc(product_id: str, data: Dict[str, Any]):
    db.collection("products").document(product_id).set(data, merge=True)

def update_product_doc(product_id: str, data: Dict[str, Any]):
    db.collection("products").document(product_id).update(data)

def get_product_doc(product_id: str):
    doc = db.collection("products").document(product_id).get()
    return doc.to_dict() if doc.exists else None

def create_audit_entry(audit: Dict[str, Any]):
    db.collection("audits").add({**audit, "timestamp": firestore.SERVER_TIMESTAMP})
