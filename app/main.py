# app/main.py
from fastapi import FastAPI, Depends, Header, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from .auth import router as auth_router
from .schemas import ProcessImageRequest, ApproveRejectRequest, EditProductRequest
from .config import settings
from .utils import require_api_key, verify_firebase_token
from .firestore_client import write_product_doc, update_product_doc, create_audit_entry, db, get_product_doc
from .gemini_client import call_gemini_with_image
from .admin_tools import approve_product, reject_product
from typing import Dict
import uuid
from google.cloud import firestore
from firebase_admin import auth as firebase_auth

app = FastAPI(title="Product AI Backend")

# CORS - allow your front-end origin(s) from settings
# ALLOWED_ORIGINS is already parsed as a list in config.py
print(f"[CORS] Configuring CORS with {len(settings.ALLOWED_ORIGINS)} allowed origin(s)")
if settings.ALLOWED_ORIGINS != ["*"]:
    print(f"[CORS] Allowed origins: {', '.join(settings.ALLOWED_ORIGINS)}")
else:
    print(f"[CORS] Allowing all origins (*)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)

@app.post("/api/v1/products", dependencies=[Depends(require_api_key)])
def create_product(payload: Dict):
    """
    Optional server-side creation if client wants to create product document server-side.
    But the recommended flow is:
      - client uploads image to Firebase Storage
      - client writes initial product doc to Firestore with status 'processing'
      - client calls /process-image to trigger AI
    This endpoint is included to support server-side creation flows as needed.
    """
    product_id = payload.get("productId") or str(uuid.uuid4())
    write_product_doc(product_id, payload)
    return {"ok": True, "productId": product_id}

@app.post("/api/v1/process-image", dependencies=[Depends(require_api_key)])
async def process_image(req: ProcessImageRequest, background_tasks: BackgroundTasks):
    """
    Server endpoint to trigger AI processing for an uploaded Firebase Storage image.
    Protected by SERVER API key (require_api_key).
    This runs AI in a background task and returns 202 Accepted.
    """
    try:
        # Validate OpenAI API key is configured
        if not settings.OPENAI_API_KEY:
            raise HTTPException(
                status_code=500, 
                detail="OPENAI_API_KEY not configured. Please set OPENAI_API_KEY in your .env file"
            )
        
        # Validate product - add retry logic in case of Firestore initialization issues
        try:
            prod = get_product_doc(req.productId)
        except Exception as firestore_error:
            error_str = str(firestore_error)
            if "does not exist" in error_str or "404" in error_str:
                raise HTTPException(
                    status_code=500, 
                    detail=f"Firestore database not initialized. Please create a Firestore database in Native mode at: https://console.cloud.google.com/firestore/create?project={settings.FIREBASE_PROJECT_ID or 'your-project-id'}"
                )
            elif "403" in error_str or "permissions" in error_str.lower() or "insufficient" in error_str.lower():
                raise HTTPException(
                    status_code=500,
                    detail=f"Firestore permissions error: {error_str}. Please grant 'Cloud Datastore User' role to your service account."
                )
            raise HTTPException(status_code=500, detail=f"Firestore error: {error_str}")
        
        if not prod:
            raise HTTPException(status_code=404, detail=f"Product not found: {req.productId}")

        image_url = req.imageUrl
        if not image_url:
            raise HTTPException(status_code=400, detail="imageUrl is required")

        # Update status to processing (if not already)
        try:
            update_product_doc(req.productId, {
                "status": "processing",
                "updatedAt": firestore.SERVER_TIMESTAMP
            })
        except Exception as firestore_error:
            error_str = str(firestore_error)
            if "403" in error_str or "permissions" in error_str.lower():
                raise HTTPException(
                    status_code=500,
                    detail=f"Firestore permissions error: {error_str}. Please grant 'Cloud Datastore User' role to your service account at: https://console.cloud.google.com/iam-admin/iam?project={settings.FIREBASE_PROJECT_ID or 'your-project-id'}"
                )
            raise

        # Launch background task
        background_tasks.add_task(_do_ai_and_update, req.productId, image_url)
        return {"ok": True, "status": "processing"}
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

async def _do_ai_and_update(product_id: str, image_url: str):
    """
    Background task that calls OpenAI, updates Firestore with results and sets status: pending.
    """
    import traceback
    try:
        print(f"[AI Processing] Starting for product {product_id}, image: {image_url}")
        result = await call_gemini_with_image(image_url, product_id)
        
        # Check if result has errors
        if result.get("raw", {}).get("error"):
            error_msg = result["raw"]["error"]
            print(f"[AI Processing] Error in result: {error_msg}")
            raise RuntimeError(f"OpenAI API error: {error_msg}")
        
        # Validate we got meaningful data
        if not result.get("title") or not result.get("description"):
            print(f"[AI Processing] Missing title or description in result")
            raise ValueError("OpenAI returned incomplete data (missing title or description)")
        
        print(f"[AI Processing] Successfully generated: title='{result.get('title')[:50]}...'")
        
        # Prepare ai and doc data
        ai_data = {
            "originalAi": {
                "title": result.get("title"),
                "description": result.get("description"),
                "keywords": result.get("keywords"),
                "model": settings.OPENAI_MODEL,
                "prompt": f"image_url:{image_url}",
                "rawResponse": result.get("raw"),
                "generatedAt": firestore.SERVER_TIMESTAMP
            },
            "title": result.get("title"),
            "description": result.get("description"),
            "keywords": result.get("keywords"),
            "status": "pending",
            "updatedAt": firestore.SERVER_TIMESTAMP
        }
        update_product_doc(product_id, ai_data)
        print(f"[AI Processing] Updated Firestore for product {product_id}")
        
        # create audit
        create_audit_entry({
            "productId": product_id,
            "action": "ai_generated",
            "actorUid": "system",
            "actorEmail": "system",
            "meta": {"model": settings.OPENAI_MODEL}
        })
    except Exception as e:
        error_msg = str(e)
        error_trace = traceback.format_exc()
        print(f"[AI Processing] ERROR for product {product_id}: {error_msg}")
        print(f"[AI Processing] Traceback: {error_trace}")
        
        # mark pending with error note so admin can review
        update_product_doc(product_id, {
            "status": "pending",
            "aiMeta": { 
                "error": error_msg,
                "traceback": error_trace
            },
            "updatedAt": firestore.SERVER_TIMESTAMP
        })
        create_audit_entry({
            "productId": product_id,
            "action": "ai_error",
            "actorUid": "system",
            "actorEmail": "system",
            "meta": {"error": error_msg}
        })


@app.put("/api/v1/products/{product_id}")
def edit_product(product_id: str, payload: EditProductRequest, Authorization: str = Header(None)):
    """
    Owner edits their product's mutable fields: title, description, keywords.
    Client must include Firebase ID token in Authorization header.
    """
    if not Authorization or not Authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Authorization")
    id_token = Authorization.split(" ", 1)[1]
    decoded = verify_firebase_token(id_token)
    uid = decoded.get("uid")

    prod = get_product_doc(product_id)
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")
    if prod.get("ownerId") != uid:
        raise HTTPException(status_code=403, detail="Not the owner")

    # Allowed fields for owner edit
    update_fields = {}
    if payload.title is not None:
        update_fields["title"] = payload.title
    if payload.description is not None:
        update_fields["description"] = payload.description
    if payload.keywords is not None:
        update_fields["keywords"] = payload.keywords

    if not update_fields:
        raise HTTPException(status_code=400, detail="No editable fields provided")

    update_fields["updatedAt"] = firestore.SERVER_TIMESTAMP
    update_product_doc(product_id, update_fields)

    # Audit entry
    create_audit_entry({
        "productId": product_id,
        "action": "edited",
        "actorUid": uid,
        "actorEmail": decoded.get("email"),
        "meta": update_fields
    })

    return {"ok": True}


@app.post("/api/v1/products/{product_id}/soft-delete")
def soft_delete(product_id: str, Authorization: str = Header(None)):
    """
    Owner or admin may soft-delete (set deletedAt and status: deleted).
    """
    if not Authorization or not Authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Authorization")
    id_token = Authorization.split(" ", 1)[1]
    decoded = verify_firebase_token(id_token)
    uid = decoded.get("uid")
    is_admin = decoded.get("admin", False)

    prod = get_product_doc(product_id)
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")
    if prod.get("ownerId") != uid and not is_admin:
        raise HTTPException(status_code=403, detail="Not allowed")

    update_product_doc(product_id, {
        "status": "deleted",
        "deletedAt": firestore.SERVER_TIMESTAMP,
        "updatedAt": firestore.SERVER_TIMESTAMP
    })

    create_audit_entry({
        "productId": product_id,
        "action": "deleted",
        "actorUid": uid,
        "actorEmail": decoded.get("email")
    })
    return {"ok": True}


@app.post("/api/v1/admin/approve", dependencies=[Depends(require_api_key)])
def admin_approve(req: ApproveRejectRequest, Authorization: str = Header(None)):
    """
    Admin approve. Protected by SERVER API key, and also requires a valid Firebase ID token in Authorization header
    which must have admin custom claim (set by /auth/login).
    """
    if not Authorization or not Authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Authorization")
    id_token = Authorization.split(" ", 1)[1]
    decoded = verify_firebase_token(id_token)
    if not decoded.get("admin", False):
        raise HTTPException(status_code=403, detail="Admin claim required")

    try:
        approve_product(req.productId, decoded.get("uid"), decoded.get("email"))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"ok": True}

@app.post("/api/v1/admin/reject", dependencies=[Depends(require_api_key)])
def admin_reject(req: ApproveRejectRequest, Authorization: str = Header(None)):
    if not Authorization or not Authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Authorization")
    id_token = Authorization.split(" ", 1)[1]
    decoded = verify_firebase_token(id_token)
    if not decoded.get("admin", False):
        raise HTTPException(status_code=403, detail="Admin claim required")

    if not req.reason:
        raise HTTPException(status_code=400, detail="Reason required for rejection")

    try:
        reject_product(req.productId, decoded.get("uid"), decoded.get("email"), req.reason)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"ok": True}
