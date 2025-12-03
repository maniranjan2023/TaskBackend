# Backend - Product AI API

A robust RESTful API built with FastAPI, providing AI-powered product management features with Firebase integration, Firebase Storage for image storage, and Gemini AI capabilities.

## 🚀 Tech Stack

- **Framework**: [FastAPI](https://fastapi.tiangolo.com/) 0.104.0+
- **Python**: 3.11.0
- **Server**: Uvicorn (ASGI server)
- **Authentication**: Firebase Admin SDK
- **Database**: Google Cloud Firestore
- **Image Storage**: Firebase Storage
- **AI Integration**: Google Gemini API / OpenAI
- **Security**: JWT tokens, bcrypt, API keys

## 📋 Prerequisites

Before you begin, ensure you have the following:

- **Python**: Version 3.11.0 or higher ([Download](https://www.python.org/downloads/))
- **pip**: Python package manager (comes with Python)
- **Firebase Project**: A Firebase project with Firestore enabled
- **Google Cloud Service Account**: JSON credentials file for Firebase Admin
- **Firebase Storage**: Enabled in your Firebase project for image storage
- **Gemini API Key** (or OpenAI API Key): For AI features

## 🛠️ Installation

### Step 1: Clone the Repository

```bash
git clone <repository-url>
cd bxy/backend
```

### Step 2: Create Virtual Environment (Recommended)

**On Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**On macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Environment Variables Setup

Create a `.env` file in the `backend` directory with the following variables:

```env
# Firebase Configuration
FIREBASE_PROJECT_ID=your_firebase_project_id

# Firebase Service Account JSON (required)
# Paste the entire JSON content as a single-line string
GOOGLE_SERVICE_ACCOUNT_JSON={"type":"service_account","project_id":"your-project-id","private_key":"-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n","client_email":"..."}

# Firebase Storage is configured automatically via Firebase project
# No additional credentials needed - uses the same service account as Firestore

# Admin Configuration
ADMIN_EMAIL=admin@example.com
ADMIN_PASSWORD_HASH=your_bcrypt_hashed_password

# API Security
SERVER_API_KEY=your_secure_api_key_here

# AI Configuration (Choose one)
GEMINI_API_KEY=your_gemini_api_key
# OR
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4o

# Server Configuration
APP_HOST=0.0.0.0
APP_PORT=8000

# CORS Configuration - Multiple origins supported (comma-separated)
# Use "*" to allow all origins (not recommended for production)
# For local development:
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:3001
# For production (Render backend + Vercel frontend):
# ALLOWED_ORIGINS=https://your-app.vercel.app,https://your-custom-domain.com
```

#### How to Get Required Credentials:

**1. Firebase Service Account JSON:**

   **Setup Instructions:**
   - Go to [Firebase Console](https://console.firebase.google.com/)
   - Select your project
   - Go to Project Settings → Service Accounts
   - Click "Generate New Private Key"
   - Download the JSON file
   - Open the JSON file and copy its **entire contents** (all in one line, or properly formatted)
   - Add to your `.env` file as `GOOGLE_SERVICE_ACCOUNT_JSON` with the full JSON content
   - **Important**: The JSON should be stored as a string in `.env` - it will be automatically converted to a temp file for Firebase Admin SDK
   - Make sure `.env` is in your `.gitignore` so the credentials are never committed

**2. Firebase Storage Setup:**
   - Go to [Firebase Console](https://console.firebase.google.com/)
   - Select your project
   - Navigate to Storage in the left sidebar
   - Click "Get started" if Storage is not enabled yet
   - Choose your storage location (same as Firestore recommended)
   - Configure storage security rules (see rules below)
   - The same service account used for Firestore will work for Storage
   - No additional environment variables needed - Storage uses Firebase project configuration

**3. Firebase Storage Rules:**

   Configure Firebase Storage security rules to allow authenticated users to upload:
   ```javascript
   rules_version = '2';
   service firebase.storage {
     match /b/{bucket}/o {
       match /user_uploads/{userId}/{allPaths=**} {
         allow read: if request.auth != null;
         allow write: if request.auth != null && request.auth.uid == userId;
       }
     }
   }
   ```

**4. Gemini API Key:**
   - Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
   - Create a new API key
   - Copy and add to `GEMINI_API_KEY`

**5. Generate Admin Password Hash:**
   ```bash
   python scripts/gen_admin_hash.py
   ```
   Enter your admin password when prompted, then copy the generated hash to `ADMIN_PASSWORD_HASH`

**6. Generate Secure API Key:**
   Use a secure random string generator or:
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

## 🏃 Running the Application

### Development Mode

Start the development server with auto-reload:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:
- **API**: [http://localhost:8000](http://localhost:8000)
- **Interactive Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Alternative Docs**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

### Production Mode

For production, use the start script:

**On Linux/macOS:**
```bash
chmod +x start.sh
./start.sh
```

**On Windows:**
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Or manually:
```bash
uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
```

## 📁 Project Structure

```
backend/
├── app/                    # Main application package
│   ├── __pycache__/       # Python cache files
│   ├── admin_tools.py     # Admin-specific functions
│   ├── auth.py            # Authentication routes and logic
│   ├── (removed) cloudinary_client.py  # No longer used - using Firebase Storage instead
│   ├── config.py          # Configuration and settings
│   ├── deps.py            # Dependency injection
│   ├── firestore_client.py # Firestore database operations
│   ├── gemini_client.py   # Gemini AI integration
│   ├── main.py            # FastAPI application entry point
│   ├── models.py          # Data models
│   ├── schemas.py         # Pydantic schemas
│   └── utils.py           # Utility functions
├── scripts/                # Utility scripts
│   ├── gen_admin_hash.py  # Generate admin password hash
│   └── prepare_json_for_render.py  # Prepare JSON for deployment
├── requirements.txt        # Python dependencies
├── runtime.txt            # Python version specification
├── start.sh               # Production start script
└── .env                   # Environment variables (create this)
```

## 🔌 API Endpoints

### Authentication
- `POST /api/v1/auth/login` - Admin login
- `POST /api/v1/auth/verify` - Verify Firebase token

### Image Storage
- Images are uploaded directly to Firebase Storage from the frontend
- No backend signature endpoint needed - Firebase Storage handles authentication

### Product Management
- `POST /api/v1/process-image` - Process product image with AI
- `POST /api/v1/admin/approve` - Approve a product (admin only)
- `POST /api/v1/admin/reject` - Reject a product (admin only)
- `PUT /api/v1/product/edit` - Edit product details

### Health Check
- `GET /` - Health check endpoint
- `GET /docs` - Interactive API documentation (Swagger UI)
- `GET /redoc` - Alternative API documentation

## 🔐 Authentication & Security

### Firebase Token Authentication
Most endpoints require a Firebase ID token in the Authorization header:
```
Authorization: Bearer <firebase_id_token>
```

### Admin Authentication
Admin endpoints require:
1. Admin login via `/api/v1/auth/login` to get an admin token
2. Include the admin token in the Authorization header

### API Key Protection
Some endpoints may require a server API key. Include it in headers or as a query parameter as configured.

## 🗄️ Database Schema

The application uses Firestore collections:

- **products**: Product documents with fields like:
  - `title`, `description`, `keywords`
  - `imageUrl` (Firebase Storage download URL)
  - `storagePath` (Firebase Storage path)
  - `status` (processing/pending/approved/rejected)
  - `ownerId`, `ownerEmail`
  - `createdAt`, `updatedAt`

- **audit_log**: Audit trail for admin actions

## 🧪 Testing

### Manual Testing with Swagger UI

1. Start the server
2. Navigate to [http://localhost:8000/docs](http://localhost:8000/docs)
3. Use the interactive interface to test endpoints

### Testing with cURL

Example: Process uploaded image
```bash
curl -X POST "http://localhost:8000/api/v1/process-image" \
  -H "Content-Type: application/json" \
  -H "x-api-key: YOUR_SERVER_API_KEY" \
  -d '{"productId": "product-id", "storagePath": "user_uploads/user-id/image.jpg", "imageUrl": "https://..."}'
```

## 🐛 Troubleshooting

### Import Errors

If you encounter import errors:
```bash
# Make sure you're in the backend directory
cd backend

# Activate virtual environment
source venv/bin/activate  # Linux/macOS
# OR
venv\Scripts\activate     # Windows

# Reinstall dependencies
pip install -r requirements.txt
```

### Firebase Connection Issues

- Verify `GOOGLE_APPLICATION_CREDENTIALS` points to a valid JSON file
- Check that the service account has Firestore permissions
- Ensure `FIREBASE_PROJECT_ID` matches your Firebase project

### Port Already in Use

Change the port:
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8001
```

### CORS Issues

Update `ALLOWED_ORIGINS` in `.env` to include your frontend URL(s). You can specify multiple origins separated by commas:
```env
# Single origin
ALLOWED_ORIGINS=http://localhost:3000

# Multiple origins (comma-separated)
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:3001,https://yourdomain.com,https://staging.yourdomain.com

# Allow all origins (development only, not recommended for production)
ALLOWED_ORIGINS=*
```

The backend automatically parses comma-separated origins and configures CORS accordingly.

### Firebase Storage Upload Issues

- Verify Firebase Storage is enabled in your Firebase project
- Check Firebase Storage security rules allow authenticated uploads
- Ensure the user is authenticated before attempting upload
- Verify the storage bucket name matches your Firebase project

## 📦 Deployment

### Render.com

1. Connect your GitHub repository
2. Set build command: `pip install -r requirements.txt`
3. Set start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Add all environment variables in Render dashboard
5. For service account JSON, use `GOOGLE_SERVICE_ACCOUNT_JSON` with the full JSON as a string

**Important: CORS Configuration for Render Deployment**

When deploying to Render, your backend will get a URL like: `https://your-app-name.onrender.com`

In your Render environment variables, set `ALLOWED_ORIGINS` to include your frontend URLs:

```env
# Example: Frontend on Vercel
ALLOWED_ORIGINS=https://your-app.vercel.app,https://your-custom-domain.com

# Example: Frontend on Vercel with preview deployments
ALLOWED_ORIGINS=https://your-app.vercel.app,https://your-app-git-main.vercel.app,https://your-custom-domain.com

# Example: Include localhost for local development + production
ALLOWED_ORIGINS=http://localhost:3000,https://your-app.vercel.app,https://your-custom-domain.com
```

**Note**: 
- Replace `your-app-name` with your actual Render service name
- Replace `your-app.vercel.app` with your actual Vercel deployment URL
- If you have a custom domain for Vercel, include that as well
- You can include multiple origins separated by commas

### Other Platforms

The application can be deployed to:
- **Heroku**: Use Procfile with `web: uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **AWS**: Use Elastic Beanstalk or EC2
- **Google Cloud**: Use Cloud Run or App Engine
- **DigitalOcean**: Use App Platform or Droplets

### Environment Variables for Production

Make sure to set all required environment variables in your deployment platform:
- Firebase credentials
- Firebase Storage configuration
- Admin credentials
- API keys
- CORS origins

## 🔧 Configuration

### CORS Settings

Configure allowed origins in `.env`. The backend supports multiple origins separated by commas:
```env
# Multiple origins (comma-separated, no spaces needed)
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:3001,https://yourdomain.com,https://staging.yourdomain.com

# Single origin
ALLOWED_ORIGINS=http://localhost:3000

# Allow all origins (development only, not recommended for production)
ALLOWED_ORIGINS=*
```

The configuration is automatically parsed and applied to the CORS middleware. Each origin is trimmed of whitespace, so you can format it with or without spaces after commas.

### AI Model Selection

Choose between Gemini and OpenAI by setting the respective API key:
- Set `GEMINI_API_KEY` for Gemini
- Set `OPENAI_API_KEY` for OpenAI (also set `OPENAI_MODEL`)

## 📚 Additional Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Firebase Admin SDK](https://firebase.google.com/docs/admin/setup)
- [Firebase Storage Documentation](https://firebase.google.com/docs/storage)
- [Google Gemini API](https://ai.google.dev/docs)
- [Uvicorn Documentation](https://www.uvicorn.org/)

## 🛠️ Utility Scripts

### Generate Admin Password Hash

```bash
python scripts/gen_admin_hash.py
```

Enter your desired admin password, and the script will output a bcrypt hash to use in `.env`.

### Prepare JSON for Render

If deploying to Render, you may need to prepare the service account JSON:
```bash
python scripts/prepare_json_for_render.py
```

## 🤝 Contributing

1. Create a feature branch
2. Make your changes
3. Test thoroughly
4. Update documentation
5. Submit a pull request

## 📝 License

[Add your license information here]

## 🆘 Support

For issues and questions:
- Check the troubleshooting section above
- Review the API documentation at `/docs`
- Check Firebase Console for service issues (Firestore, Storage, Authentication)
- Open an issue in the repository

## ⚠️ Security Notes

- Never commit `.env` files or service account JSON files
- Use strong, unique API keys
- Regularly rotate credentials
- Keep dependencies updated
- Use HTTPS in production
- Implement rate limiting for production
- Review Firestore security rules

