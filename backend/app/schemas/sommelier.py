from pydantic import BaseModel, Field

from app.schemas.catalog import ProductPublic


class SommelierQuestion(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class SommelierAnswerPublic(BaseModel):
    mode: str
    answer: str
    insufficient_data: bool
    sources: list[ProductPublic]
    unsupported_criteria: list[str]
