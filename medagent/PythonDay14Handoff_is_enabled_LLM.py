import os
import asyncio
from dotenv import load_dotenv, find_dotenv
from agents import trace, Agent, Runner, handoff, AsyncOpenAI, RunContextWrapper, OpenAIChatCompletionsModel, function_tool
from dataclasses import dataclass

# ── Phoenix Tracing (disabled) ────────────────────────────────────────────
# from phoenix.otel import register
# from openinference.instrumentation.openai_agents import OpenAIAgentsInstrumentor
# tracer_provider = register(project_name="day4-tool-call", endpoint="http://localhost:6006/v1/traces")
# OpenAIAgentsInstrumentor().instrument(tracer_provider=tracer_provider)
# ──────────────────────────────────────────────────────────────────────────

# ── OpenAI Tracing (built-in to agents SDK) ───────────────────────────────
# Traces are sent to platform.openai.com/traces automatically when
# OPENAI_API_KEY is set. Use trace() context manager to name your runs.
# ──────────────────────────────────────────────────────────────────────────

load_dotenv(find_dotenv())

os.environ["OPENAI_API_KEY"] = os.getenv("OPENAI_API_KEY", "")

# ── LLM Setup (OpenRouter — Qwen) ──────────────────────────────────────────
client = AsyncOpenAI(
    api_key=os.getenv("Qwen_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
    default_headers={
        "HTTP-Referer": "http://localhost",
        "X-Title": "AI Agents Course",
    }
)

model = OpenAIChatCompletionsModel(
    model="openrouter/free",
    openai_client=client
)

@dataclass
class User:
    name:str
    is_premium:bool
    profession:str
  # STEP 2 — Gatekeeper function
def only_for_admin(ctx: RunContextWrapper, agent: Agent) -> bool:
    if ctx.context.profession.lower() in ["engineer", "developer"]:
        return False
    else:
        return True
    # is_admin = ctx.context.get("is_admin", False)
    # print(f"[GATE] is_admin={is_admin} → {'ALLOWED ✅' if is_admin else 'BLOCKED ❌'}")
    # return is_admin


# STEP 3 — Two specialist agents
secret_agent = Agent(
    name="Secret Agent",
    instructions="You are a classified AI. Greet the user and say you handle top-secret requests.",
    model=model,
)

public_agent = Agent(
    name="Public Agent",
    instructions="You are a public assistant. Help the user with general questions.",
    model=model,
)


# STEP 4 — Reception agent with is_enabled wired in
reception_agent = Agent(
    name="Reception Agent",
    instructions=(
        "You are a receptionist. "
        "If the user asks for secret or classified info, transfer to Secret Agent. "
        "Otherwise transfer to Public Agent. "
        "Always transfer — never answer yourself."
    ),
    model=model,
    handoffs=[
        handoff(agent=secret_agent, is_enabled=only_for_admin),  # gated
        public_agent,                                              # always on
    ],
)


# STEP 5 — Run both scenarios
USER_MESSAGE = "I need access to classified information."

users = User(name="Alice", is_premium=True, profession="Engineer")

print("\n" + "=" * 50)
print(f"SCENARIO: {users.name} - {users.profession}")
print("=" * 50)

result = Runner.run_sync(
    reception_agent,
    USER_MESSAGE,
    context= users
)

print(f"Handled by : {result.last_agent.name}")
print(f"Response   : {result.final_output}")
