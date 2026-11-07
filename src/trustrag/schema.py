"""Pydantic validation for documents, benchmark questions, and run provenance."""
from __future__ import annotations
from pydantic import BaseModel, Field, model_validator


class Source(BaseModel):
    doc_id: str = Field(pattern=r"^[a-zA-Z0-9_-]+$")
    path: str
    title: str
    source_url: str | None = None
    license: str
    permission: str = Field(description="Brief justification for local use")
    corpus_type: str = "real"


class Page(BaseModel):
    page_id: str
    doc_id: str
    page_num: int = Field(ge=1)
    text: str
    image_path: str
    pdf_sha256: str
    license: str
    source_url: str | None = None
    image_sha256: str


class EvidencePage(BaseModel):
    doc_id: str
    page_num: int = Field(ge=1)

    @property
    def id(self) -> str:
        return f"{self.doc_id}:p{self.page_num:03}"


class Question(BaseModel):
    question_id: str
    question_type: str
    question: str = Field(min_length=8)
    reference_answer: str
    relevant_pages: list[EvidencePage] = Field(default_factory=list)
    answerable: bool
    source_document: str | None = None
    annotation_method: str = "manual"

    @model_validator(mode="after")
    def consistency(self):
        if self.answerable and not self.relevant_pages:
            raise ValueError("Answerable questions require at least one relevant page")
        if not self.answerable and self.relevant_pages:
            raise ValueError("Unanswerable questions must have no relevant pages")
        return self


class Benchmark(BaseModel):
    dataset_name: str
    corpus_type: str = "real"
    description: str
    reviewed_by: str = "unreviewed"
    questions: list[Question]

    @model_validator(mode="after")
    def unique_ids(self):
        ids = [q.question_id for q in self.questions]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate question_id")
        return self
