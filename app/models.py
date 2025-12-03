# app/models.py
from pydantic import BaseModel
from typing import List, Optional

class Product(BaseModel):
    ownerId: str
    storagePath: str
    imageUrl: str
    title: Optional[str]
    description: Optional[str]
    keywords: Optional[List[str]]
    status: str
