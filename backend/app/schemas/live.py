from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints, Field


class LiveSessionRequest(BaseModel):

    sdp: Annotated[
        str,
        StringConstraints(min_length=1, max_length=65536)
    ]

class LiveSessionResponse(BaseModel):

    session_id: str
    sdp: str

class TranscriptFragment(BaseModel):

    event_id: str = Field(
        min_length=1,
        max_length=255
    )

    role: Literal["user", "assistant"]

    delta: str = Field(max_length=4000)

    start_ms: int = Field(ge=0)

    end_ms: int = Field(ge=0)


class LiveDelegationRequest(BaseModel):

    conversation_id: int = Field(gt=0)

    delegation_id: str = Field(
        min_length=1,
        max_length=255
    )

    offset_ms: int = Field(ge=0)

    fragments: list[TranscriptFragment] = Field(
        max_length=400
    )


class LiveDelegationResponse(BaseModel):

    delegation_id: str

    reply: str


class LiveArchiveRequest(BaseModel):

    conversation_id: int = Field(gt=0)

    session_id: str = Field(
        min_length=1,
        max_length=255
    )

    fragments: list[TranscriptFragment] = Field(
        max_length=5000
    )

    closure_confirmed: bool

    learn: bool = False


class LiveArchiveResponse(BaseModel):

    saved: bool

    already_saved: bool

    message_count: int

    learned: int | None = None
