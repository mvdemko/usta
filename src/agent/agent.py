import os

from google.adk.agents.llm_agent import LlmAgent
from google.adk.models.lite_llm import LiteLlm

from settings import settings

os.environ["ANTHROPIC_API_KEY"] = settings.anthropic_api_key

# --- Example Agent using Anthropic's Claude Haiku (non-Vertex) ---
# (Requires ANTHROPIC_API_KEY)
root_agent = LlmAgent(
    model=LiteLlm(model="anthropic/claude-haiku-5-5"),
    name="claude_direct_agent",
    instruction="You are an assistant powered by Claude Haiku.",
    # ... other agent parameters
)
