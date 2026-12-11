from pydantic import BaseModel, ConfigDict
from datetime import datetime

class HealthResponse(BaseModel):
    status: str
    service: str

class StoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    slug: str
    headline: str
    summary: str
    status: str
    content_type: str
    published_at: datetime | None = None
