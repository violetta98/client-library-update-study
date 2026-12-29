"""lastmile-ai/aiconfig: run a PaLM prompt of the project without network and show which transport was used."""
import asyncio
import json
import os
import tempfile
import traceback

os.environ.setdefault("OPENAI_API_KEY", "x")
os.environ["GOOGLE_API_KEY"] = "x"
import google.generativeai as palm  # noqa: E402
from aiconfig.Config import AIConfigRuntime  # noqa: E402
from google.generativeai import client  # noqa: E402

with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
    json.dump({"name": "a", "description": "", "schema_version": "latest", "metadata": {"parameters": {}, "models": {"PaLM Chat": {}}},
               "prompts": [{"name": "prompt1", "input": "a", "metadata": {"model": {"name": "PaLM Chat"}}}]}, f)
config = AIConfigRuntime.from_config(f.name)
try:
    asyncio.run(asyncio.wait_for(config.run("prompt1", {}), 90))
except Exception as error:
    files = [f.filename.split("site-packages/")[-1] for f in traceback.extract_tb(error.__traceback__)]
    print("in the project:", [f.split("/src/")[-1] for f in files if "aiconfig" in f], "| last library file:", files[-1], "|", type(error).__name__, str(error)[:150].replace("\n", " "))
print(palm.__version__, type(client.get_default_discuss_client().transport).__name__)
