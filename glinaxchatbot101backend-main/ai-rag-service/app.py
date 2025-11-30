from fastapi import FastAPI, Request, Header, HTTPException, UploadFile, File, Form,APIRouter
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
import psycopg2
import os
from openai import OpenAI
import httpx
from rag import answer_with_auto
import shutil
import mimetypes
from PyPDF2 import PdfReader

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

app = FastAPI()

# Allow backend/frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database connection
def get_db_connection():
    return psycopg2.connect(
        host=os.getenv("PG_HOST", "localhost"),
        database=os.getenv("PG_DATABASE"),
        user=os.getenv("PG_USER"),
        password=os.getenv("PG_PASSWORD"),
        port=os.getenv("PG_PORT", 5432)
    )


router = APIRouter()

RAG_API_URL = os.getenv("OPENAI_API_KEY") # ✅ Your running RAG system endpoint

app = FastAPI()

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.post("/respond")
async def respond(
    request: Request,
    x_user_id: int = Header(None),
    conversation_id: int = Form(None),
    message: str = Form(None),
    file: UploadFile = File(None)
):
    """
    Handles text, image, and PDF uploads and returns AI-generated response
    using the RAG system.
    """
    if not x_user_id:
        raise HTTPException(status_code=401, detail="Missing user ID header")

    user_id = x_user_id

    # 🧩 Handle JSON body if not FormData
    if not (conversation_id or message):
        try:
            data = await request.json()
            conversation_id = data.get("conversation_id")
            message = data.get("message", "")
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid or missing data")

    if not conversation_id:
        raise HTTPException(status_code=400, detail="Missing conversation_id")

    conn = get_db_connection()
    cur = conn.cursor()

    # 🧠 Get previous context (last 15 messages)
    cur.execute("""
        SELECT message, is_bot 
        FROM chats 
        WHERE user_id = %s AND conversation_id = %s
        ORDER BY created_at ASC
        LIMIT 15
    """, (user_id, conversation_id))
    rows = cur.fetchall()

    conversation_history = [
        {"role": "assistant" if is_bot else "user", "content": msg}
        for msg, is_bot in rows
    ]

    # 📂 Handle file uploads
    file_info = None
    extracted_text = ""

    if file:
        file_path = os.path.join(UPLOAD_DIR, file.filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        mime_type, _ = mimetypes.guess_type(file_path)
        file_info = f"[User uploaded file: {file.filename} ({mime_type or 'unknown'})]"
        conversation_history.append({"role": "user", "content": file_info})

        # 📘 Handle PDF extraction
        if mime_type and "pdf" in mime_type:
            try:
                pdf_reader = PdfReader(file_path)
                for page in pdf_reader.pages:
                    extracted_text += page.extract_text() or ""
                extracted_text = extracted_text.strip()

                if extracted_text:
                    conversation_history.append({
                        "role": "user",
                        "content": f"Extracted from PDF ({file.filename}): {extracted_text[:1500]}..."
                    })
            except Exception as e:
                print("PDF extraction error:", e)
                conversation_history.append({
                    "role": "user",
                    "content": f"(Unable to extract text from {file.filename})"
                })

        # 🖼 Handle image uploads (just reference, not OCR yet)
        elif mime_type and mime_type.startswith("image"):
            conversation_history.append({
                "role": "user",
                "content": f"(Image {file.filename} uploaded)"
            })

    # Add current message
    if message:
        conversation_history.append({"role": "user", "content": message})
    else:
        message = "[File sent]" if file else ""

    # 🧩 Generate AI answer from your RAG system
    try:
        answer = answer_with_auto(message, conversation_history)
    except Exception as e:
        print("RAG error:", e)
        raise HTTPException(status_code=500, detail=f"RAG system error: {str(e)}")

    # 💾 Save user + AI messages to DB
    try:
        if message:
            cur.execute("""
                INSERT INTO chats (user_id, conversation_id, message, is_bot)
                VALUES (%s, %s, %s, %s)
            """, (user_id, conversation_id, message, False))

        if file_info:
            cur.execute("""INSERT INTO chats (user_id, conversation_id, message, is_bot)
                VALUES (%s, %s, %s, %s)
            """, (user_id, conversation_id, file_info, False))

        cur.execute("""
            INSERT INTO chats (user_id, conversation_id, message, is_bot)
            VALUES (%s, %s, %s, %s)
        """, (user_id, conversation_id, answer, True))

        conn.commit()
    except Exception as db_err:
        conn.rollback()
        print("Database error:", db_err)

    cur.close()
    conn.close()

    return {"reply": answer}


