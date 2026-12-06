from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints


class ChatRequest(BaseModel):
    conversation_id: int = Field(gt=0)

    message: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=10000
        )
    ]


class ChatResponse(BaseModel):
    conversation_id:int
    reply: str
    model: str