# # app/config.py
# import os
# from dotenv import load_dotenv
# from pathlib import Path

# load_dotenv()

# class Settings:
#     FIREBASE_PROJECT_ID: str = os.getenv("FIREBASE_PROJECT_ID")
#     GOOGLE_APPLICATION_CREDENTIALS: str = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")


#     ADMIN_EMAIL: str = os.getenv("ADMIN_EMAIL")
#     ADMIN_PASSWORD_HASH: str = os.getenv("ADMIN_PASSWORD_HASH")

#     SERVER_API_KEY: str = os.getenv("SERVER_API_KEY")

#     OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY")
#     OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o")

#     APP_HOST: str = os.getenv("APP_HOST", "0.0.0.0")
#     APP_PORT: int = int(os.getenv("APP_PORT", "8000"))

# settings = Settings()

import os
import json
from dotenv import load_dotenv

load_dotenv()

def _load_google_credentials():
    """Load Google credentials from environment variable and create temp file."""
    _service_account_json = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")
    if not _service_account_json:
        raise ValueError(
            "GOOGLE_SERVICE_ACCOUNT_JSON environment variable is required. "
            "Please set it in your .env file with the full JSON content of your service account key."
        )
    
    try:
        # Strip whitespace and parse JSON
        _service_account_json = _service_account_json.strip()
        service_account_data = json.loads(_service_account_json)
        
        # Validate required fields
        required_fields = ['type', 'project_id', 'private_key', 'client_email']
        missing_fields = [field for field in required_fields if field not in service_account_data]
        if missing_fields:
            raise ValueError(f"Missing required fields in service account JSON: {missing_fields}")
        
        # Write to temp file for Firebase Admin SDK (it requires a file path)
        import tempfile
        temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json')
        json.dump(service_account_data, temp_file, indent=2)
        temp_file.close()
        print(f"[Config] Successfully created temp credentials file from GOOGLE_SERVICE_ACCOUNT_JSON")
        return temp_file.name
    except json.JSONDecodeError as e:
        raise ValueError(
            f"Failed to parse GOOGLE_SERVICE_ACCOUNT_JSON as valid JSON: {e}. "
            "Please ensure the JSON is properly formatted and contains all required fields."
        )
    except Exception as e:
        raise ValueError(f"Error processing GOOGLE_SERVICE_ACCOUNT_JSON: {e}")

class Settings:
    FIREBASE_PROJECT_ID: str = os.getenv("FIREBASE_PROJECT_ID")
    GOOGLE_APPLICATION_CREDENTIALS: str = _load_google_credentials()
    
    ADMIN_EMAIL: str = os.getenv("ADMIN_EMAIL")
    ADMIN_PASSWORD_HASH: str = os.getenv("ADMIN_PASSWORD_HASH")
    
    SERVER_API_KEY: str = os.getenv("SERVER_API_KEY")
    
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o")
    
    APP_HOST: str = os.getenv("APP_HOST", "0.0.0.0")
    APP_PORT: int = int(os.getenv("APP_PORT", "8000"))
    
    # Parse ALLOWED_ORIGINS from comma-separated string to list
    # Default to localhost origins for development
    _allowed_origins_str = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:3001,http://127.0.0.1:3000,http://127.0.0.1:3001")
    if _allowed_origins_str == "*":
        ALLOWED_ORIGINS: list = ["*"]
    else:
        # Split by comma, strip whitespace, and filter out empty strings
        ALLOWED_ORIGINS: list = [
            origin.strip() 
            for origin in _allowed_origins_str.split(",") 
            if origin.strip()
        ]
    
    # Log allowed origins for debugging (but don't print full list if it's too long)
    if len(ALLOWED_ORIGINS) <= 5:
        print(f"[Config] Allowed CORS origins: {ALLOWED_ORIGINS}")
    else:
        print(f"[Config] Allowed CORS origins: {len(ALLOWED_ORIGINS)} origin(s) configured")

settings = Settings()
