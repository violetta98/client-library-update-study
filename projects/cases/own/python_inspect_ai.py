"""UKGovernmentBEIS/inspect_ai: ask a Groq model one question through the model interface of the project."""
import asyncio
import os

from inspect_ai.model import get_model

model = get_model("groq/m", base_url=os.environ["SERVICE_URL"], api_key="x")
print(asyncio.run(model.generate("a")).completion)
