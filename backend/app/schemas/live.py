from typing import Annotated

from pydantic import BaseModel, StringConstraints

class LiveSessionRequest(BaseModel):

    sdp: Annotated[
        str,
        StringConstraints(min_length=1, max_length=65536)
    ]

class LiveSessionResponse(BaseModel):

    session_id: str
    sdp: str