# app/schemas.py
from pydantic import BaseModel, Field
from typing import List, Optional

class ProcessImageRequest(BaseModel):
    productId: str
    storagePath: str
    imageUrl: Optional[str] = None

class ApproveRejectRequest(BaseModel):
    productId: str
    reason: Optional[str] = None

class EditProductRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    keywords: Optional[List[str]] = None
