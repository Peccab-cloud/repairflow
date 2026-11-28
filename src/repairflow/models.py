from enum import Enum
from pydantic import BaseModel, Field


class FailureCategory(str, Enum):
    TEST_FAILURE = "test_failure"
    DEPENDENCY_IMPORT = "dependency_import"
    LINT_BUILD = "lint_build"
    UNKNOWN = "unknown"


class Diagnosis(BaseModel):
    category: FailureCategory
    summary: str
    evidence: list[str] = Field(default_factory=list)
    confidence: float = 0.0
class RootCause(BaseModel):
    hypothesis: str
    evidence: list[str] = Field(default_factory=list)
    confidence: float = 0.0
    explanation: str

class PatchProposal(BaseModel):
    file_path: str
    original_code: str
    proposed_code: str
    diff: str
    explanation: str
    confidence: float = 0.0

