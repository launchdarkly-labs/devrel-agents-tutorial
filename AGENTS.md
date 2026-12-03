# AGENTS.md

Companion code for the LaunchDarkly tutorial series *Chaos to Clarity: Defensible AI Systems*. A FastAPI service runs a LangGraph supervisor that routes to a security agent (PII detection) and a support agent (RAG over `kb/`), with every model, prompt, and tool selection delivered by LaunchDarkly AI configs. The tutorials are the product; the code exists so a reader can follow them.

## Setup and commands

- Python 3.12 via `uv`. `uv sync` installs runtime deps; `uv sync --group dev` adds pytest and ruff.
- `cp .env.example .env`. `LD_SDK_KEY` is always required. Choose one model auth path: `AUTH_METHOD=sso` (AWS Bedrock, needs `AWS_PROFILE` + `AWS_REGION`) or `AUTH_METHOD=api-key` (`ANTHROPIC_API_KEY`/`OPENAI_API_KEY`). `OPENAI_API_KEY` is also needed to rebuild embeddings.
- API: `uv run uvicorn api.main:app --reload --port 8000`. Smoke check: `curl localhost:8000/health`, then POST `/chat`.
- UI: `uv run streamlit run ui/chat_interface.py --server.port 8501`.
- Embeddings: `uv run python initialize_embeddings.py --force`. `data/vector_store/` is committed so CI never calls OpenAI; rebuild and commit it only when `kb/` changes.
- LaunchDarkly configuration: Part 1 creates the initial project, tools, and AI configs in the LaunchDarkly UI; Parts 2 and 3 provision segments, variations, targeting rules, and experiment arms through the LaunchDarkly hosted MCP server (`https://mcp.launchdarkly.com/mcp`) using `configs/ai_config_manifest.yaml` as the variation reference.
- Lint: `uv run ruff check <files you touched>`. The codebase carries a pre-existing ruff baseline (dozens of findings); fix only what your change introduces so PR diffs stay reviewable.

## Verification

Unit tests live in `tests/` and run offline without LaunchDarkly or LLM credentials:

- Unit tests: `uv run pytest` (covers fallback config loading, tracking attribution, Bedrock inference-profile resolution, security boundary isolation, tool-call caps, and manifest/tool schemas).

End-to-end verification:

1. `uv run pytest` passes.
2. API starts clean with your `.env` and `/health` returns 200.
3. A `/chat` request routes through supervisor → security/support and the response names the served config variation.
4. CI (`.github/workflows/ai-config-validation.yml`) runs `uv run pytest` plus the `ld-aic-cicd` validator and LLM judge against the live LaunchDarkly project on every PR. The live judge steps need org secrets, so expect those to run on the PR rather than locally.

Done means steps 1–3 pass locally for the tutorial part you changed.

## Names are contracts

Tutorial readers create these by hand in the LaunchDarkly UI, so the same strings appear in the tutorials, the manifest, and the code. Renaming one means renaming all three.

- Project `multi-agent-chatbot`
- AI Configs `supervisor-agent`, `security-agent`, `support-agent`
- Tools `search_v2`, `reranking`
- Variations `supervisor-basic`, `pii-detector`, `rag-search-enhanced`

## Tutorials are published MDX

`README.md`, `tutorial_2.md`, and `tutorial_3.md` are synced verbatim into the LaunchDarkly docs site. Keep the frontmatter, `<Callout>`, `<Frame>`, and `<Note>` components, and the `screenshots/` paths intact. Command examples in the tutorials must match what the code actually accepts; when you change a CLI flag or env var, update the tutorial in the same commit.

## Branches

`main` is Part 1. `tutorial-2` and `tutorial-3` hold the code state for Parts 2 and 3; `tutorial/agent-graphs` is the newer Agent Graphs rewrite. Work on the branch that matches the tutorial part you are changing; the parts diverge deliberately.

## Bedrock

Model IDs in LaunchDarkly should use regional inference-profile IDs (`us.anthropic.claude-...`, `eu.anthropic.claude-...`, or `global.anthropic.claude-...`). `utils/bedrock_helpers.py` routes each variation's `bedrock-runtime` client to the matching AWS geographic partition (`eu-central-1` for `eu.*`, `us-east-1` for `us.*`) and prefixes bare model IDs from `AWS_REGION` when needed. `AccessDeniedException` usually means the account in `AWS_PROFILE` differs from the one named in the error message.
