
import uuid
import traceback
from pathlib import Path

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    Form,
    HTTPException,
    Request,
    Response
)
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, RedirectResponse
from pydantic import BaseModel

import auth
from email_service import send_otp_email

# ============================================
# IMPORT PROJECT MODULES
# ============================================

from ocr.pdf_extractor import extract_text_from_pdf
from ocr.image_extractor import extract_text_from_image

from processing.text_preprocessor import clean_extracted_text

from processing.form_analyzer import (
    analyze_document,
    extract_form_fields,
    extract_document_references
)

from processing.document_categorizer import (
    categorize_documents,
    get_urgent_application_requirements
)

from processing.gemini_service import explain_form


# ============================================
# APPLICATION CONFIGURATION
# ============================================

app = FastAPI(
    title="FormSaathi AI",
    description="Multilingual Form Understanding and Application Assistance Platform",
    version="1.0.0"
)

BASE_DIR = Path(__file__).resolve().parent

UPLOAD_DIR = BASE_DIR / "uploads"
FRONTEND_DIR = BASE_DIR / "frontend"

UPLOAD_DIR.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".jpg",
    ".jpeg",
    ".png"
}

MAX_FILE_SIZE = 10 * 1024 * 1024

SESSION_COOKIE = "formsaathi_session"
SESSION_MAX_AGE = 7 * 24 * 60 * 60


# ============================================
# FRONTEND CONFIGURATION
# ============================================

app.mount(
    "/static",
    StaticFiles(directory=str(FRONTEND_DIR)),
    name="static"
)


# ============================================
# REQUEST MODELS
# ============================================

class ExplainRequest(BaseModel):
    extracted_text: str
    language: str = "English"


class SignupRequest(BaseModel):
    name: str
    email: str
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str


class VerifyOTPRequest(BaseModel):
    email: str
    otp: str


class ResendOTPRequest(BaseModel):
    email: str


# ============================================
# AUTHENTICATION HELPERS
# ============================================

def get_logged_in_user(request: Request):
    token = request.cookies.get(SESSION_COOKIE)

    user = auth.get_current_user(token)

    return user


def require_user(request: Request):
    user = get_logged_in_user(request)

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Please log in to continue."
        )

    return user


def set_login_cookie(response: Response, token: str):
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        max_age=SESSION_MAX_AGE,
        httponly=True,
        secure=False,  # Set True when deployed using HTTPS.
        samesite="lax",
        path="/"
    )


# ============================================
# AUTHENTICATION ROUTES
# ============================================

@app.get("/")
async def home(request: Request):

    user = get_logged_in_user(request)

    if user:
        return RedirectResponse(
            url="/app",
            status_code=303
        )

    return RedirectResponse(
        url="/login",
        status_code=303
    )


@app.get("/login")
async def login_page(request: Request):

    user = get_logged_in_user(request)

    if user:
        return RedirectResponse(
            url="/app",
            status_code=303
        )

    login_file = FRONTEND_DIR / "login.html"

    if not login_file.exists():
        raise HTTPException(
            status_code=404,
            detail="Login page not found."
        )

    return FileResponse(login_file)


@app.get("/app")
async def application_dashboard(request: Request):

    user = get_logged_in_user(request)

    if user is None:
        return RedirectResponse(
            url="/login",
            status_code=303
        )

    dashboard_file = FRONTEND_DIR / "index.html"

    if not dashboard_file.exists():
        raise HTTPException(
            status_code=404,
            detail="Dashboard page not found."
        )

    return FileResponse(dashboard_file)


# ============================================
# SIGNUP API - SEND SIX-DIGIT OTP
# ============================================

@app.post("/auth/signup")
async def signup(data: SignupRequest):

    try:
        result = auth.start_signup(
            data.name,
            data.email,
            data.password
        )

        send_otp_email(
            result["email"],
            result["otp"]
        )

        return {
            "message": "A six-digit verification code has been sent to your email.",
            "email": result["email"],
            "status": "otp_sent"
        }

    except auth.AuthError as error:

        print(f"SIGNUP ERROR: {error}")

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        print("SIGNUP EMAIL ERROR:")
        traceback.print_exc()

        raise HTTPException(
            status_code=502,
            detail="Unable to send verification email. Check your email configuration and try again."
        )


# ============================================
# VERIFY SIX-DIGIT OTP
# ============================================

@app.post("/auth/verify-otp")
async def verify_otp(
    data: VerifyOTPRequest,
    response: Response
):

    try:
        user = auth.verify_signup_otp(
            data.email,
            data.otp
        )

        token = auth.create_session(user["id"])

        set_login_cookie(response, token)

        return {
            "message": "Email verified and account created successfully!",
            "user": user,
            "status": "success"
        }

    except auth.AuthError as error:

        print(f"OTP VERIFICATION ERROR: {error}")

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        print("UNEXPECTED OTP VERIFICATION ERROR:")
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred during verification."
        )


# ============================================
# RESEND OTP
# ============================================

@app.post("/auth/resend-otp")
async def resend_otp(data: ResendOTPRequest):

    try:
        result = auth.resend_signup_otp(
            data.email
        )

        send_otp_email(
            result["email"],
            result["otp"]
        )

        return {
            "message": "A new six-digit verification code has been sent.",
            "status": "success"
        }

    except auth.AuthError as error:

        print(f"OTP RESEND ERROR: {error}")

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        print("UNEXPECTED OTP RESEND ERROR:")
        traceback.print_exc()

        raise HTTPException(
            status_code=502,
            detail="Unable to resend verification email."
        )


# ============================================
# LOGIN API
# ============================================

@app.post("/auth/login")
async def login(
    data: LoginRequest,
    response: Response
):

    try:
        user = auth.authenticate_user(
            data.email,
            data.password
        )

        if user is None:
            raise HTTPException(
                status_code=401,
                detail="Incorrect email or password."
            )

        token = auth.create_session(user["id"])

        set_login_cookie(response, token)

        return {
            "message": "Login successful!",
            "user": user,
            "status": "success"
        }

    except auth.AuthError as error:

        print(f"LOGIN ERROR: {error}")

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except HTTPException:
        raise

    except Exception:

        print("UNEXPECTED LOGIN ERROR:")
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred during login."
        )


# ============================================
# LOGOUT API
# ============================================

@app.post("/auth/logout")
async def logout(
    request: Request,
    response: Response
):

    token = request.cookies.get(SESSION_COOKIE)

    auth.delete_session(token)

    response.delete_cookie(
        key=SESSION_COOKIE,
        path="/",
        httponly=True,
        secure=False,
        samesite="lax"
    )

    return {
        "message": "Logged out successfully.",
        "status": "success"
    }


# ============================================
# CURRENT ACCOUNT API
# ============================================

@app.get("/auth/me")
async def current_account(request: Request):

    user = require_user(request)

    return {
        "user": user,
        "status": "success"
    }


# ============================================
# DOCUMENT PROCESSING FUNCTION
# ============================================

async def process_document(
    file: UploadFile,
    user_id: int
):

    try:

        if not file.filename:
            raise HTTPException(
                status_code=400,
                detail="Please select a file."
            )

        original_filename = Path(file.filename).name

        file_extension = Path(original_filename).suffix.lower()

        if file_extension not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail="Only PDF, JPG, JPEG and PNG files are supported."
            )

        contents = await file.read()

        if not contents:
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is empty."
            )

        if len(contents) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=400,
                detail="File size must not exceed 10 MB."
            )

        # Each user gets a separate upload directory.
        user_upload_dir = UPLOAD_DIR / str(user_id)
        user_upload_dir.mkdir(parents=True, exist_ok=True)

        unique_filename = (
            f"{uuid.uuid4()}{file_extension}"
        )

        file_path = user_upload_dir / unique_filename

        with open(file_path, "wb") as uploaded_file:
            uploaded_file.write(contents)

        # TEXT EXTRACTION

        if file_extension == ".pdf":

            extracted_text = extract_text_from_pdf(
                str(file_path)
            )

        else:

            extracted_text = extract_text_from_image(
                str(file_path)
            )

        # TEXT CLEANING

        cleaned_text = clean_extracted_text(
            extracted_text
        )

        if not cleaned_text.strip():
            raise HTTPException(
                status_code=422,
                detail="No readable text was found in the uploaded document."
            )

        # DOCUMENT ANALYSIS

        document_analysis = analyze_document(
            cleaned_text
        )

        document_type = document_analysis["document_type"]

        # FORM FIELD EXTRACTION

        form_fields = extract_form_fields(
            cleaned_text,
            document_type
        )

        # DOCUMENT REFERENCES

        document_references = extract_document_references(
            cleaned_text
        )

        # DOCUMENT CATEGORISATION

        categorized_documents = categorize_documents(
            document_references
        )

        # DOCUMENT 41 REQUIREMENTS

        document_numbers = {
            document["document_number"]
            for document in document_references
        }

        urgent_application_requirements = None

        if 41 in document_numbers:

            urgent_application_requirements = (
                get_urgent_application_requirements()
            )

        return {

            "original_filename": original_filename,

            "saved_filename": unique_filename,

            "file_size": len(contents),

            "extracted_text": cleaned_text,

            "document_analysis": document_analysis,

            "form_fields": form_fields,

            "document_references": document_references,

            "categorized_documents": categorized_documents,

            "urgent_application_requirements": (
                urgent_application_requirements
            ),

            "file_path": str(file_path)

        }

    except HTTPException:
        raise

    except Exception:

        print("DOCUMENT PROCESSING ERROR:")
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="Document processing failed."
        )


# ============================================
# VIEW ORIGINAL DOCUMENT
# ============================================

@app.get("/document/{filename}")
async def view_document(
    filename: str,
    request: Request
):

    user = require_user(request)

    safe_filename = Path(filename).name

    if safe_filename != filename:
        raise HTTPException(
            status_code=400,
            detail="Invalid filename."
        )

    # Only search inside the logged-in user's folder.
    user_upload_dir = UPLOAD_DIR / str(user["id"])

    file_path = user_upload_dir / safe_filename

    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    return FileResponse(file_path)


# ============================================
# UPLOAD DOCUMENT API
# ============================================

@app.post("/upload")
async def upload_document(
    request: Request,
    file: UploadFile = File(...)
):

    user = require_user(request)

    result = await process_document(
        file,
        user["id"]
    )

    return {

        "message": "Form uploaded successfully!",

        "original_filename": result["original_filename"],

        "saved_filename": result["saved_filename"],

        "file_size": result["file_size"],

        "document_analysis": result["document_analysis"],

        "extracted_text": result["extracted_text"],

        "form_fields": result["form_fields"],

        "document_references": result["document_references"],

        "categorized_documents": result["categorized_documents"],

        "urgent_application_requirements": (
            result["urgent_application_requirements"]
        )

    }


# ============================================
# AI EXPLANATION API
# ============================================

@app.post("/explain")
async def generate_explanation(
    http_request: Request,
    request: ExplainRequest
):

    require_user(http_request)

    try:

        explanation = explain_form(
            request.extracted_text,
            request.language
        )

        return {

            "message": "Form explanation generated successfully!",

            "language": request.language,

            "explanation": explanation,

            "status": "success"

        }

    except Exception:

        print("AI EXPLANATION ERROR:")
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="AI explanation failed."
        )


# ============================================
# UPLOAD AND EXPLAIN API
# ============================================

@app.post("/upload-and-explain")
async def upload_and_explain(
    request: Request,
    file: UploadFile = File(...),
    language: str = Form("English")
):

    user = require_user(request)

    try:

        # Process document for this user.
        result = await process_document(
            file,
            user["id"]
        )

        # Generate AI explanation.
        explanation = explain_form(
            result["extracted_text"],
            language
        )

        return {

            "message": "Document uploaded and explained successfully!",

            "original_filename": result["original_filename"],

            "saved_filename": result["saved_filename"],

            "file_size": result["file_size"],

            "language": language,

            "document_analysis": result["document_analysis"],

            "extracted_text": result["extracted_text"],

            "form_fields": result["form_fields"],

            "document_references": result["document_references"],

            "categorized_documents": result["categorized_documents"],

            "urgent_application_requirements": (
                result["urgent_application_requirements"]
            ),

            "explanation": explanation,

            "status": "success"

        }

    except HTTPException:
        raise

    except Exception:

        print("UPLOAD AND EXPLAIN ERROR:")
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="Upload and explanation failed."
        )
