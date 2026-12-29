# Agents Planner

You describe a job in one message. Four Gemini agents then write a plan for a team of AI agents that does this job, and
save it as one Markdown file.

Use it to get a first draft of an agent design. Or read it as a small, complete [Google ADK](https://adk.dev/) project
with agents in a fixed order, session state and three kinds of tools.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/state-keys.dark.svg">
  <img alt="Table of four agents and their documents. The task analyzer reads the request and writes subtasks. The agent designer reads subtasks and writes agent_descriptions. The workflow designer reads agent_descriptions and writes workflow_pattern. The last agent reads all three documents and saves the plan as docs/agent_system_description.md." src="docs/diagrams/state-keys.svg" width="840">
</picture>

## Write a plan

You need [uv](https://docs.astral.sh/uv/) and a [Gemini API key](https://aistudio.google.com/apikey) with billing. The
first agent uses Google Search, and [Google's price list](https://aistudio.google.com/docs/pricing#gemini-3.8-flash) has
no free searches for this model without billing. `.env.example` also shows the settings for Google Cloud.

```sh
make setup
cp .env.example .env   # add your key
uv run adk run agents_planner "Plan agents that answer customer emails"
```

The terminal prints the three documents one after the other. The plan is in `docs/agent_system_description.md`: the
purpose, the tasks, the role of each agent, the workflow and advice for the implementation. The next run replaces it.

`uv run adk web` runs the same agents in the browser, at http://127.0.0.1:8000, and shows every tool call.

A run makes at least 5 model calls. The prompts name nine pages of the ADK documentation, together about 60,000 tokens.
If the agents read all of them at once, this input costs $0.09 (at $1.50 for 1M tokens, the price from 1 January 2027).
The answers cost $7.50 for 1M tokens. This is an estimate, not a measured run.

## How it works

- The first three agents save their answers in the session state, each under the name in `output_key`. A later prompt
  reads an answer through a placeholder with the same name, for example `{subtasks}`.
- Agents 2 to 4 do not get the conversation (`include_contents="none"`). This saves tokens, because web pages that one
  agent has read are not sent to the next one. But these agents do not see your message either, so the first agent has to
  repeat every requirement.
- `google_search` runs inside Gemini. `load_web_page` comes with ADK. `save_plan` is a Python function in this project,
  so the model writes the text, and the code decides where it goes.

## Change it

| What | Where |
| --- | --- |
| Order, tools and default model of the agents, path of the plan | `agents_planner/agent.py` |
| Instructions, headings of the documents | `agents_planner/prompts.py` |
| Key, Google Cloud project, model | `.env` |

## Limits

- The agents ask no questions. Put all requirements into the first message.
- Nothing checks the plan. Read it before you build from it.
- `SequentialAgent` is deprecated in ADK 2 and will be removed. `pyproject.toml` therefore allows only versions below 3.

## Development

`make help` lists all targets. `make check` runs Ruff, Pyrefly, Skylos and the tests. The tests start `adk run` with a
local server that answers like Gemini, so they need no key. Python 3.12 or newer; the default is 3.14.

License: [MIT](LICENSE).
