from datetime import datetime
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    StringConstraints,
    AwareDatetime
)

class MemoryResponse(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )

    id: int
    key: str
    category: str
    content: str

    created_at: datetime
    updated_at: datetime


class MemoryUpdate(BaseModel):

    content: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=500
        )
    ]

    expected_updated_at: AwareDatetime

class MemoryDeleteResponse(BaseModel):

    deleted: bool