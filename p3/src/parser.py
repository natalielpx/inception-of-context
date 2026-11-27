from typing import Literal
from pydantic import BaseModel, Field


class FileEdit(BaseModel):

    path: str
    op: Literal["create", "modify", "delete"]
    content: str = ""


class ProposedPatch(BaseModel):

    summary: str
    files: list[FileEdit] = Field(min_length=1)
