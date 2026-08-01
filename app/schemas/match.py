from pydantic import BaseModel

from app.schemas.job import JobMatchResponse, JobParseResponse
from app.schemas.resume import ResumeParseResponse


class SavedMatchResultResponse(BaseModel):
    """已保存的岗位匹配结果响应体。"""

    id: int
    resume: ResumeParseResponse
    job: JobParseResponse
    match: JobMatchResponse
    score: int
    created_at: str