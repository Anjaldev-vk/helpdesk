import os
from functools import lru_cache

from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel


class Answer(BaseModel):
    found: bool
    answer: str
    source_numbers: list[int]


@lru_cache
def get_llm():
    model = ChatGoogleGenerativeAI(model=os.environ["GEMINI_MODEL"])
    return model.with_structured_output(Answer)
