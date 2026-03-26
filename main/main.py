from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks , Form
import os
import shutil
from pathlib import Path
from pdfchunks import get_chunks
from ingest import save_hybrid_index
from queryresponse import query
from fastapi.middleware.cors import CORSMiddleware
from database import sessionlocal
from databasemodels import Chat , Message ,SenderEnum
import uuid
tasks = {}
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
class chats(BaseModel):
    chat_name:str

def insert_db(name: str) -> int:
    session = sessionlocal()
    try:
        chat = Chat(chat_name=name)
        session.add(chat)
        session.commit()
        session.refresh(chat)
        return chat.id
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def delete_db(chat_id: int) -> bool:
    session = sessionlocal()
    try:
        rows = session.query(Chat).filter(Chat.id == chat_id).delete()
        session.commit()
        return rows > 0
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def rename_db(chat_id:int,chat_name:str) -> bool:
    session = sessionlocal()
    try:
        rows = session.query(Chat).filter(Chat.id == chat_id).update({"chat_name":chat_name})
        session.commit()
        return rows > 0
    except Exception:
        session.rollback()
        return False
    finally:
        session.close()

def load_db():
    session = sessionlocal()
    try:
        rows = session.query(Chat.id,Chat.chat_name).all()
        allchats = [{"id":r[0],"chatname":r[1]} for r in rows]
        return allchats
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

def load_dbmsg(chat_id):
    session = sessionlocal()
    try:
        rows = session.query(Message).filter(Message.chat_id == chat_id).order_by(Message.created_at,Message.id.asc()).all()
        return rows
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

def save_conversation(chat_id, user_query, ai_response):
    session = sessionlocal()
    try:
        session.add_all([
            Message(
                chat_id=chat_id,
                sender=SenderEnum.User,
                content=user_query
            ),
            Message(
                chat_id=chat_id,
                sender=SenderEnum.AI,
                content=ai_response
            )
        ])
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



UPLOAD_DIR = "server_storage"
ALLOWED_EXTENSIONS = {
    ".pdf",
    ".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff",
    ".docx",
    ".csv",
    ".pptx"
}
os.makedirs(UPLOAD_DIR, exist_ok=True)

def process_and_index_files(task_id: str,chat_id:str):
    parent_docs = {}
    all_metadata = []
    child_text = []
    child_metadata = []
    try:
        tasks[task_id]["status"] = "running"
        nextindx=0
        chat_id = int(chat_id)
        folder = Path(f"server_storage/{chat_id}")
        for f in folder.iterdir():
            if f.suffix.lower() in ALLOWED_EXTENSIONS:
                docs, mt , ctxt ,cmt = get_chunks(f,chat_id)
                parent_docs.update(docs)
                all_metadata.extend(mt)
                child_text.extend(ctxt)
                child_metadata.extend(cmt)
        if parent_docs:
            save_hybrid_index(parent_docs=parent_docs,child_text=child_text,child_metadata=child_metadata,save_dir=f"server_storage/{chat_id}/hybrid_index")
    
        tasks[task_id]["status"] = "done"
    except Exception as e:
        print("Error :",e)
        tasks[task_id]["status"] = "error"
        tasks[task_id]["error"] = str(e)

@app.post("/upload")
async def upload_files(
    background_tasks: BackgroundTasks,
    chat_id: str = Form(...),
    files: list[UploadFile] = File(...)
):
    try:
        for file in files:
            safe_filename = os.path.basename(file.filename)
            file_path = os.path.join(f"server_storage/{chat_id}", safe_filename)

            os.makedirs(os.path.dirname(file_path), exist_ok=True)

            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

        task_id = str(uuid.uuid4())
        tasks[task_id] = {"status": "queued"}

        background_tasks.add_task(process_and_index_files, task_id, chat_id)

        return {"task_id": task_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/task-status/{task_id}")
def task_status(task_id: str):
    return tasks.get(task_id, {"status": "unknown"})

@app.post("/ask")
def getquery(data:dict): 
    user_query = data.get("query")
    chat_id = data.get("id")
    if not user_query or not chat_id :
        raise HTTPException(status_code=400,detail="No  query fetched")
    try:
        AIres = query(chat_id,user_query)
        save_conversation(chat_id=chat_id,user_query=user_query,ai_response=AIres)
        return {"AI":AIres}
    except Exception as e:
        print("Error found : ",e)
        return {"AI": "Sorry, I encountered an error while searching the documents."}

@app.post("/createnewchat")
def storechatname(data:chats):
    chat_id = insert_db(data.chat_name)
    return {"id":chat_id}

from pydantic import BaseModel
import shutil
import os

class DeleteRequest(BaseModel):
    id: int

@app.post("/deletechat")
def deletechatid(data: DeleteRequest):
    chatid = data.id

    if delete_db(chatid):
        folder_path = f"server_storage/{chatid}"

        if os.path.exists(folder_path):
            shutil.rmtree(folder_path)

        return {"delete": True}

    return {"delete": False}
    
@app.post("/renamechat")
def rename(data:dict):
    chatid = data.get("id")
    chatname = data.get("chatname")
    if(rename_db(chatid,chatname)):
        return {"rename":True}
    else:
        return {"Error":"No ID Found"}

@app.get("/loadchat")
def loadchat():
    return load_db()

@app.get("/messagefetch/{chat_id}")
def loadmsg(chat_id: int):
    rows = load_dbmsg(chat_id)

    folder = Path("server_storage") / str(chat_id) / "hybrid_index"
    vector_dir = folder / "faiss_index"

    faiss_exists = vector_dir.is_dir() and all((vector_dir / f).exists() for f in ["index.faiss", "index.pkl"])
    bm25_exists = all((folder / f).exists() for f in ["bm25.pkl", "parents.pkl"])
    has_embedding = faiss_exists and bm25_exists

    if rows:
        messages = [
            {
                "id": m.id,
                "chat_id": m.chat_id,
                "sender": m.sender.value,
                "content": m.content,
                "created_at": m.created_at
            } for m in rows
        ]
    else:
        messages = []

    return {
        "messages": messages,
        "IsEmpty": len(messages) == 0,
        "embedding": has_embedding
    }

app.mount("/", StaticFiles(directory="../frontend", html=True), name="static")
