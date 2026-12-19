from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, field_validator
GEMINI_PROMPT = """You are a helpful assistant that extracts the name and age from the user text.
You will be provided with a user text that contains information about a person, including their name and age. Your task is to extract this information and provide it in a structured format."""

GROQ_PROMPT = """You are a helpful assistant that extracts the name and age from the user text.
You will be provided with a user text that contains information about a person, including their name and age. Your task is to extract this information and provide it in a structured format."""


from typing import Literal

from pydantic import BaseModel, Field, ConfigDict, field_validator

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


class ResumePersonalDetails(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(default=None, description="Name explicitly shown in the resume.")
    email: str | None = Field(default=None, description="Email explicitly shown in the resume.")
    phone: str | None = Field(default=None, description="Phone number explicitly shown in the resume.")
    location: str | None = Field(default=None, description="Location explicitly shown in the resume.")
    professional_title: str | None = Field(default=None, description="Professional title explicitly shown in the resume.")
    linkedin_url: AnyHttpUrl | None = Field(default=None, description="LinkedIn URL explicitly shown in the resume.")
    portfolio_url: AnyHttpUrl | None = Field(default=None, description="Portfolio URL explicitly shown in the resume.")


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


class JobRequirements(BaseModel):
    model_config = ConfigDict(extra="forbid")

    required_skills: list[str] = Field(min_length=1, max_length=15)
    experience_expectations: list[str] = Field(min_length=1, max_length=8)
    competencies: list[str] = Field(min_length=1, max_length=10)


class InterviewQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^q[1-9][0-9]*$")
    category: str = Field(min_length=1, max_length=80)
    question: str = Field(min_length=10, max_length=1000)
    difficulty: Literal["easy", "medium", "hard"]
    evaluation_criteria: list[str] = Field(min_length=2, max_length=8)
    max_followups: int = Field(ge=0, le=5)


class InterviewQuestionSet(BaseModel):
    model_config = ConfigDict(extra="forbid")

    questions: list[InterviewQuestion] = Field(min_length=5, max_length=10)
    resume_summary: str | None = Field(description="Factual resume summary, or null when no resume text is available.")
    personal_details: ResumePersonalDetails

    @field_validator("questions")
    @classmethod
    def unique_questions(cls, questions: list[InterviewQuestion]) -> list[InterviewQuestion]:
        normalized_questions = [" ".join(item.question.casefold().split()) for item in questions]
        if len(normalized_questions) != len(set(normalized_questions)):
            raise ValueError("Interview questions must not be duplicated")
        if len({item.id for item in questions}) != len(questions):
            raise ValueError("Interview question IDs must be unique")
        return questions