from ingest import github_repo_to_embeddings
from fastapi import FastAPI, Depends
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from database import sessionLocal, engine, ChatHistory, Base
from workflows.codebase import CodebaseState,workflow
from sqlalchemy.orm import Session
import uuid
import state
from relationships import extract_relationships

app = FastAPI()

print("🔥🔥🔥 THIS IS MY BACKEND MAIN.PY 🔥🔥🔥")

@app.get("/test-cors")
def test_cors():
    return {"message": "CORS test"}

Base.metadata.create_all(bind=engine)

app.add_middleware(
    CORSMiddleware,
    allow_origins=['http://localhost:3000', 'http://localhost:3001', 'https://github-codebase-explainer.vercel.app'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

class IngestRequest(BaseModel):
    repo_url: str

class AskRequest(BaseModel):
    question: str
    threadId: str | None = None


def get_db():
    db = sessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/ingest")
def github_ingest(request: IngestRequest):

    print("🔥 STEP A: INGEST ENDPOINT ENTERED")
    print("Repository URL:", request.repo_url)

    print("🔥 STEP B: CALLING github_repo_to_embeddings")

    result = github_repo_to_embeddings(request.repo_url)

    print("🔥 STEP C: RETURNED FROM github_repo_to_embeddings")
    print("Documents loaded:", result["docs_loaded"])

    print("🔥 STEP D: CALLING extract_relationships")

    architecture = extract_relationships(result["docs"])

    print("🔥 STEP E: RETURNED FROM extract_relationships")

    nodes = architecture["nodes"]
    edges = architecture["edges"]

    state.is_ingested = True
    state.nodes = nodes
    state.edges = edges

    print("🔥 STEP F: INGESTION COMPLETED")

    return {
        "status": "Ingestion complete. Ready to answer questions.",
        "docs_loaded": result["docs_loaded"],
        "nodes": nodes,
        "edges": edges
    }

@app.post("/ask")
def github_ask(request: AskRequest):
    print("🔥 ASK ENDPOINT CALLED")
    print("Question:", request.question)
    print("Thread ID:", request.threadId)

    if not state.is_ingested:
        return {"answer": "Please ingest a GitHub repo first."}
    
    thread_id = request.threadId or str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    
    ans = workflow.invoke(
        {
            'main_query': request.question,
        },
        config=config
    )

    print("FINAL GRAPH STATE:")
    print(ans)
    print("FINAL STATE KEYS:")
    print(ans.keys())
    
    db = sessionLocal()
  
    db.add(ChatHistory(
      thread_id=thread_id,
      question=request.question,
      message=request.question,
      role="human"
    ))

   
    db.add(ChatHistory(
      thread_id=thread_id,
      question=request.question,
      message=ans["answer"],
      role="ai"
    ))
    db.commit()
    db.close()
    
    return {"answer": ans["answer"], "query_type": ans["flowtype"]}

@app.post("/new-session")
def new_session():
    thread_id = str(uuid.uuid4())
    return {"thread_id": thread_id}

@app.get("/sessions")
def get_sessions(db: Session = Depends(get_db)):
    sessions = db.query(ChatHistory.thread_id).distinct().all()
    return {"sessions": [s[0] for s in sessions]}

@app.get("/history/{thread_id}")
def get_history(thread_id: str,db: Session = Depends(get_db)):
    messages=db.query(ChatHistory).filter(ChatHistory.thread_id == thread_id).all();
    return {"history": [{"role": msg.role, "message": msg.message} for msg in messages]}
    
@app.delete("/delete/session/{thread_id}")
def delete_session(thread_id: str, db: Session = Depends(get_db)):
    db.query(ChatHistory).filter(
        ChatHistory.thread_id == thread_id
    ).delete()
    db.commit()
    return {"message": "Session deleted successfully."}

@app.get("/status")
def get_status():
    if state.is_ingested:
        return {"status": "Ingestion complete. Ready to answer questions."}
    else:
        return {"status": "Ingestion not yet complete. Please ingest a GitHub repo first."}
print("🔥 REGISTERED ROUTES:")
for route in app.routes:
    print(route.path, route.methods)
print("🔥🔥 END OF MAIN.PY REACHED")