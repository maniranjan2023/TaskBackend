# app/gemini_client.py (renamed but kept for compatibility - now uses OpenAI)
from openai import OpenAI
from .config import settings
from typing import Dict, Any
import json
import re
import asyncio
from concurrent.futures import ThreadPoolExecutor

# Thread pool for running synchronous operations
_executor = ThreadPoolExecutor(max_workers=5)

async def call_gemini_with_image(image_url: str, product_id: str) -> Dict[str, Any]:
    """
    Calls OpenAI API with Firebase Storage image URL and returns structured output.
    Expected return: {"title": "...", "description": "...", "keywords": ["a","b"]}
    Note: Function name kept as call_gemini_with_image for backward compatibility.
    """
    if not settings.OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY not configured. Set OPENAI_API_KEY in .env")

    # Create prompt for product description
    prompt = """You are an expert product copywriter and SEO specialist. Analyze this product image and generate compelling product information.

Return ONLY a valid JSON object with the following structure (no markdown, no code blocks, just pure JSON):
{
  "title": "A concise, SEO-friendly product title (max 60 characters)",
  "description": "A detailed product description in 1 paragraphs (70-90 words) covering features, use cases, materials, and benefits",
  "keywords": ["keyword1", "keyword2", "keyword3", "keyword4", "keyword5"]
}

Requirements:
- Title: Should be catchy, descriptive, and include the main product type
- Description: Should be engaging, highlight key features, materials, and use cases. Write in a professional but friendly tone.
- Keywords: Provide 5-10 relevant keywords that customers might search for (include product type, features, materials, use cases)

Return ONLY the JSON object, nothing else."""

    try:
        # Run OpenAI API call in thread pool (it's synchronous)
        def call_openai():
            client = OpenAI(api_key=settings.OPENAI_API_KEY)
            response = client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": image_url}}
                        ]
                    }
                ],
                max_tokens=800
            )
            return response.choices[0].message.content.strip()
        
        # Execute in thread pool for async compatibility
        response_text = await asyncio.get_event_loop().run_in_executor(_executor, call_openai)
        
        # Try to parse JSON from response
        # Remove markdown code blocks if present
        response_text = re.sub(r'```json\s*', '', response_text)
        response_text = re.sub(r'```\s*', '', response_text)
        response_text = response_text.strip()
        
        # Parse JSON
        try:
            candidate = json.loads(response_text)
        except json.JSONDecodeError:
            # Try to extract JSON from text
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                candidate = json.loads(json_match.group(0))
            else:
                raise ValueError("No valid JSON found in response")
        
        # Normalize and extract fields
        title = candidate.get("title", "").strip()
        description = candidate.get("description", "").strip()
        keywords = candidate.get("keywords", [])
        
        # Ensure keywords is a list
        if isinstance(keywords, str):
            keywords = [k.strip() for k in keywords.split(",") if k.strip()]
        elif not isinstance(keywords, list):
            keywords = []
        
        # Validate we got meaningful data
        if not title or not description:
            raise ValueError("Response missing required fields (title or description)")
        
        return {
            "title": title,
            "description": description,
            "keywords": keywords,
            "raw": candidate
        }
        
    except Exception as e:
        # Log and re-raise exception instead of returning error object
        error_msg = str(e)
        import traceback
        print(f"[OpenAI Client] Error: {error_msg}")
        traceback.print_exc()
        raise RuntimeError(f"OpenAI API call failed: {error_msg}") from e
