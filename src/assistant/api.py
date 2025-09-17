from fastapi import FastAPI
from pydantic import BaseModel

from .config import settings
from .vectorstore import VectorStore
from .rag import answer_question

app = FastAPI(title="Personalized Educational Assistant")


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    answer: str


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    store = VectorStore(settings.index_dir)
    store.load()
    result = answer_question(req.question, store, settings.top_k)
    return AskResponse(answer=result["answer"])
