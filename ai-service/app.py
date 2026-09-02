"""API FastAPI : point d'entree HTTP vers le pipeline LangGraph."""
import json

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from core.logging import log
from pipeline.graph import ask as run_pipeline

app = FastAPI(title="DataLensAI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AskRequest(BaseModel):
    question: str


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/api/ask")
async def ask(req: AskRequest):
    question = req.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question vide")
    log.info(f"Question recue: {question}")
    resultat = await run_pipeline(question)
    log.info("===== JSON GENERE =====")
    log.info(json.dumps(resultat, indent=2, ensure_ascii=False))
    log.info("======================")
    return resultat
