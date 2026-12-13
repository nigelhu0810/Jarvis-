from datetime import datetime 
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, ConfigDict

class ConversationCreate(BaseModel):
    title: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=255
        )
    ] = "New conversation"

class ConversationSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    created_at: datetime

class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    content: str
    created_at: datetime

class ConversationDetail(ConversationSummary):
    messages: list[MessageResponse]


class ConversationRename (BaseModel):

    title: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=255
        )
    ]

class ConversationDeleteResponse(BaseModel):

    deleted:bool

