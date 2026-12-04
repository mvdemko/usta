import os

from google.adk.agents.llm_agent import LlmAgent
from google.adk.models.lite_llm import LiteLlm

from settings import settings

from .tools import tournaments

os.environ["ANTHROPIC_API_KEY"] = settings.anthropic_api_key

# Each area (tournaments now; league captaining and play later) lives in its own
# module under tools/ with its TOOLS and INSTRUCTION. Add new areas to AREAS.
AREAS = [tournaments]

INSTRUCTION = """
You are a USTA tennis assistant for a player who enters tournaments and plays on,
and captains, USTA league teams. Answer from the tools' data rather than general
knowledge, and say when the data can't answer a question.

When talking to the user, describe what you can do in plain language ("I can check
how current the data is"). Never mention tool or function names, parameters, file
names, or other implementation details.
""" + "".join(
    area.INSTRUCTION for area in AREAS
)

root_agent = LlmAgent(
    model=LiteLlm(model="anthropic/claude-haiku-5-5"),
    name="usta_agent",
    description="USTA tennis assistant for tournaments and league play.",
    instruction=INSTRUCTION,
    tools=[tool for area in AREAS for tool in area.TOOLS],
)
