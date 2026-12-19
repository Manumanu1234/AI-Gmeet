from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, field_validator
GEMINI_PROMPT = """You are a helpful assistant that extracts the name and age from the user text.
You will be provided with a user text that contains information about a person, including their name and age. Your task is to extract this information and provide it in a structured format."""

GROQ_PROMPT = """You are a helpful assistant that extracts the name and age from the user text.
You will be provided with a user text that contains information about a person, including their name and age. Your task is to extract this information and provide it in a structured format."""


from pydantic import BaseModel, Field, ConfigDict

class EvaluationResults(BaseModel):
    model_config = ConfigDict(extra="forbid")
    age: int = Field(
        ...,
        description="The age of the person extracted from the user text."
    )
    name: str = Field(
        ...,
        description="The name of the person extracted from the user text."
    )


class ResumeRoleAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    github_url: AnyHttpUrl | None = Field(default=None, description="GitHub profile URL found in the resume, if present.")
    leetcode_url: AnyHttpUrl | None = Field(default=None, description="LeetCode profile URL found in the resume, if present.")
    role_match_score: int = Field(ge=0, le=100, description="Evidence-based match score from 0 to 100 for the supplied role.")
    fit_summary: str = Field(description="Brief explanation of the resume's match to the role.")
    strengths: list[str] = Field(description="Relevant skills and experience evidenced in the resume.")
    gaps: list[str] = Field(description="Important role requirements not evidenced in the resume.")

    @field_validator("github_url")
    @classmethod
    def only_github_urls(cls, value: AnyHttpUrl | None):
        if value and value.host.lower().removeprefix("www.") != "github.com":
            return None
        return value

    @field_validator("leetcode_url")
    @classmethod
    def only_leetcode_urls(cls, value: AnyHttpUrl | None):
        if value and value.host.lower().removeprefix("www.") != "leetcode.com":
            return None
        return value