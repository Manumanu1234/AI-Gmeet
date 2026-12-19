from langchain_litellm import ChatLiteLLMRouter
from langchain_core.prompts import ChatPromptTemplate
from .lite_llm_data import LiteLLMData
from .schemas_prompts import GEMINI_PROMPT, GROQ_PROMPT, EvaluationResults
from litellm import completion_cost
from dotenv import load_dotenv
import os
import asyncio
from typing import Type
from pydantic import BaseModel
load_dotenv()
class LiteLLMConfig(LiteLLMData):
    def __init__(self,GEMINI_PROMPT,GROQ_PROMPT):
        super().__init__()
        self.GEMINI_PROMPT=GEMINI_PROMPT
        self.GROQ_PROMPT=GROQ_PROMPT

    async def gemini_structured(self, system_prompt: str, user_text: str, schema: Type[BaseModel]):
        structured_model = self.gemini_lanchain.with_structured_output(schema)
        return await structured_model.ainvoke([
            ("system", system_prompt),
            ("human", user_text),
        ])

    async def gemini(self,user_text: str):
        response = await self.gemini_router.acompletion(
            model="gemini",
            messages=[
                {"role": "system", "content": self.GEMINI_PROMPT},
                {"role": "user", "content": user_text},
            ],
        )

        #for debugging and cost calculation

        cost = completion_cost(completion_response=response)
        deployment = response._hidden_params.get("model_id", "?")
        print("#"*100)
        print(f"#{deployment:<32} Called Model")
        print("\nInput tokens: ", response.usage.prompt_tokens)
        print("Output tokens:", response.usage.completion_tokens)
        print(f"Cost:         ${cost:.8f}")
        print("#"*100)
        return response.choices[0].message.content
    async def groq(self, user_text: str):
        response = await self.groq_router.acompletion(
            model="groq",
            messages=[
                {
                    "role": "system",
                    "content": self.GROQ_PROMPT
                },
                {
                    "role": "user",
                    "content": f"""
                                Extract the name and age from the user text.
                                {user_text}
                                """
                }
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "results",
                    "strict": True,
                    "schema": EvaluationResults.model_json_schema()
                }
            }
        )

        result = EvaluationResults.model_validate_json(
            response.choices[0].message.content
        )

        print("#" * 100)

        deployment = response._hidden_params.get("model_id", "?")
        print(f"#{deployment:<32} Called Model")
        print(result)
        print("#" * 100)

        return result
async def main():
    obj = LiteLLMConfig(
        GEMINI_PROMPT=GEMINI_PROMPT,
        GROQ_PROMPT=GROQ_PROMPT
    )
    ans1=await obj.groq("My name is John Doe and I am 30 years old.")
    ans2=await obj.gemini("What is the capital of France?")
    print(ans2)
if __name__ == "__main__":
    asyncio.run(main())