"""Four agents in a fixed order write the plan of a multi-agent system.

`output_key` saves the answer of an agent in the session state. A later prompt reads it
through a placeholder with the same name, for example {subtasks} in prompts.py.
"""

import os
from pathlib import Path

from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.tools import google_search
from google.adk.tools.load_web_page import load_web_page

from . import prompts

# ADK loads .env before it imports this file.
MODEL = os.environ.get("GOOGLE_GENAI_MODEL") or "gemini-3.8-flash"
PLAN_FILE = Path("docs/agent_system_description.md")


def save_plan(content: str) -> str:
    """Save the plan. An older plan is replaced.

    Args:
        content: The complete plan in Markdown.
    """
    PLAN_FILE.parent.mkdir(exist_ok=True)
    PLAN_FILE.write_text(content, encoding="utf-8")
    return f"The plan is saved in {PLAN_FILE}"


task_analyzer = LlmAgent(
    name="TaskAnalyzerAgent",
    description="Breaks the task down into subtasks.",
    model=MODEL,
    instruction=prompts.TASK_ANALYZER,
    tools=[google_search],
    output_key="subtasks",
)

# include_contents="none" leaves out the conversation so far, with all web pages that
# earlier agents have read. The prompt names the documents that the agent needs.
agent_designer = LlmAgent(
    name="AgentDesignerAgent",
    description="Designs an agent for each subtask.",
    model=MODEL,
    instruction=prompts.AGENT_DESIGNER,
    include_contents="none",
    tools=[load_web_page],
    output_key="agent_descriptions",
)

workflow_designer = LlmAgent(
    name="WorkflowDesignerAgent",
    description="Selects the workflow pattern for the agents.",
    model=MODEL,
    instruction=prompts.WORKFLOW_DESIGNER,
    include_contents="none",
    tools=[load_web_page],
    output_key="workflow_pattern",
)

final_description = LlmAgent(
    name="FinalDescriptionAgent",
    description="Writes the plan and saves it.",
    model=MODEL,
    instruction=prompts.FINAL_DESCRIPTION,
    include_contents="none",
    tools=[save_plan],
)

root_agent = SequentialAgent(
    name="PlanningAgents",
    sub_agents=[task_analyzer, agent_designer, workflow_designer, final_description],
)
