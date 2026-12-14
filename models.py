

# Definition wie Antworten und Anfragen aussehen

from pydantic import BaseModel, Field;

class QuestionRequest(BaseModel):
    question: str = Field(..., min_length=3, examples=["Was ist bei einem Glasschaden gedeckt?"]);
    top_k: int = Field(default=3, ge=1, le=10, description="Anzahl der relevanten Textstellen");

class Source(BaseModel):
    document: str
    page: int
    snippet: str

class AnswerResponse(BaseModel):
    answer: str
    source: list[Source]
    model: str
    latency_seconds: float

