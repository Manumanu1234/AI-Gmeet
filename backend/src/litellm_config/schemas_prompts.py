from pydantic import BaseModel, Field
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