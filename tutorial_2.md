# Target LangGraph agents and MCP tools with LaunchDarkly AI configs

> Read the published version on [LaunchDarkly Docs](https://launchdarkly.com/docs/tutorials/multi-agent-mcp-targeting?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=agent_control&utm_content=devrel_agents_tutorial_part2). _By Scarlett Attensil · Updated December 2026._

## Overview

Here's what nobody tells you about multi-agentic systems: the hard part isn't building them but making them profitable. One misconfigured model serving enterprise features to free users can burn $20K in a weekend. Meanwhile, you're manually juggling dozens of requirements for different user tiers, regions, and privacy compliance and each one is a potential failure point.

*Part 2 of 3 of the series: **Chaos to Clarity: Defensible AI Systems That Deliver on Your Goals***

The solution? **LangGraph multi-agent workflows** controlled by **LaunchDarkly Agent management** targeting rules that intelligently route users: paid customers get premium tools and models, free users get cost-efficient alternatives, and EU users get Mistral for enhanced privacy. Use the **[LaunchDarkly hosted MCP server](https://launchdarkly.com/docs/home/getting-started/mcp-hosted?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=agent_control&utm_content=devrel_agents_tutorial_part2)** to set up your variant-targeting matrix in 2 minutes over OAuth directly from your coding assistant.

## What You'll Build Today

In the next 18 minutes, you'll transform your basic multi-agent system with:

- **Business Tiers & MCP Integration**: Free users get internal keyword search, Paid users get premium models with RAG, external research tools and expanded tool call limits, all controlled by [LaunchDarkly Agent management](https://launchdarkly.com/docs/home/agentcontrol?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=agent_control&utm_content=devrel_agents_tutorial_part2)
- **Geographic Targeting**: EU users automatically get Mistral and Claude models (enhanced privacy), other users get cost-optimized alternatives
- **Smart Configuration**: Set up complex targeting matrices with [LaunchDarkly segments](https://launchdarkly.com/docs/home/flags/segments?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=agent_control&utm_content=devrel_agents_tutorial_part2) and [targeting rules](https://launchdarkly.com/docs/home/flags/target?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=agent_control&utm_content=devrel_agents_tutorial_part2)

## Prerequisites

✅ **[Part 1 completed](README.md)** with exact naming:
- Project: `multi-agent-chatbot`
- AI configs: `supervisor-agent`, `security-agent`, `support-agent`
- Tools: `search_v2`, `reranking`
- Variations: `supervisor-basic`, `pii-detector`, `rag-search-enhanced`

👤 **Accounts, MCP connection, & API keys**:
- **An MCP-compatible coding assistant** (such as Cursor, Claude Code, Windsurf, or GitHub Copilot) connected to the **[LaunchDarkly hosted MCP server](https://mcp.launchdarkly.com/mcp)** via OAuth (configured below)
- **Mistral account & API key** (`MISTRAL_API_KEY` for EU privacy routing): [sign up for free at console.mistral.ai](https://console.mistral.ai/), activate the free Experiment tier (or configure an API billing budget so calls don't return `402`), then open **API Keys** and create a key
- **OpenAlex account** (free, OAuth browser sign-in): [sign up at openalex.org/signup](https://openalex.org/signup) so you can authorize the OpenAlex MCP server in Step 1 (includes about 500 searches per day)

🔑 **Add to your `.env` file**:
```bash
MISTRAL_API_KEY=your-key       # Get from https://console.mistral.ai/
```

### Connect the LaunchDarkly Hosted MCP Server

Connect your coding assistant to the [LaunchDarkly hosted MCP server](https://launchdarkly.com/docs/home/getting-started/mcp-hosted?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=agent_control&utm_content=devrel_agents_tutorial_part2) at `https://mcp.launchdarkly.com/mcp`. It authenticates in your browser with OAuth, issues short-lived two-hour tokens that refresh automatically, enforces your LaunchDarkly member role, and lets you approve write calls directly in your editor.

**Option 1: Connect from the install page (fastest)**

1. Open [https://mcp.launchdarkly.com/mcp](https://mcp.launchdarkly.com/mcp) in your browser.
2. *(Optional)* Under **Connection settings**, scope which toolsets and write permissions your client receives, ensuring **Agent management** (`ai-configs`) and **Feature management** (`flags`, for segments) have write access enabled.
3. Choose your AI client (Cursor, Claude Code, Windsurf, or GitHub Copilot) and follow the browser OAuth prompt.
4. Return to your editor and approve the **Add MCP server** or **Connect** dialog when prompted.

**Option 2: Configure your AI client manually**

```json
// Cursor (.cursor/mcp.json)
{
  "mcpServers": {
    "launchdarkly": {
      "url": "https://mcp.launchdarkly.com/mcp",
      "headers": {}
    }
  }
}
```

```bash
# Claude Code
claude mcp add --transport http "launchdarkly" "https://mcp.launchdarkly.com/mcp"
```

## Step 1: Add External Research Tools (4 minutes)

Your agents need more than just your internal documents. **Model Context Protocol (MCP)** connects AI assistants to live external data and they agents become orchestrators of your digital infrastructure, tapping into databases, communication tools, development platforms, and any system that matters to your business. MCP tools run as separate servers that your agents call when needed.

> The [MCP Registry](https://registry.modelcontextprotocol.io) serves as a community-driven directory for discovering available MCP servers - like an app store for MCP tools. For this tutorial, we'll install ArXiv locally and connect to the hosted [OpenAlex MCP server](https://mcp.openalex.org).

Install external research capabilities:

```bash
# Install ArXiv MCP server for academic paper search
uv tool install arxiv-mcp-server

# Sign in to the OpenAlex MCP server for scholarly works and citations
uv run python tools_impl/openalex_auth.py
```

The OpenAlex sign-in opens your browser:
1. If you do not already have an OpenAlex account, click **Sign up** at [openalex.org/signup](https://openalex.org/signup) (free, includes about 500 MCP searches a day) and verify your email.
2. Sign in and click **Authorize** when prompted. Your OAuth tokens are saved locally to `.openalex_tokens.json` (gitignored, owner-only) and refresh automatically.

**MCP Tools Added:**
- **arxiv_search**: Live academic paper search (Paid users)
- **openalex_search**: Scholarly works with citation counts (Paid users)

These tools integrate with your agents via LangGraph while LaunchDarkly controls which users get access to which tools.

## Step 2: Configure the Targeting Matrix with LaunchDarkly MCP (2 minutes)

Use your coding assistant and the [LaunchDarkly hosted MCP server](https://launchdarkly.com/docs/home/getting-started/mcp-hosted?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=agent_control&utm_content=devrel_agents_tutorial_part2) to provision the entire variant-targeting matrix in one pass. Your coding assistant reads `configs/ai_config_manifest.yaml` in your local clone and calls LaunchDarkly's MCP tools over your OAuth session. Your chat application code stays unchanged.

**What this step provisions**:
- **3 new tools**: Creates `search_v1` (basic keyword search), `arxiv_search`, and `openalex_search` (MCP research tools), while keeping `search_v2` and `reranking` from Part 1
- **4 combined user segments** (`eu-free`, `eu-paid`, `other-free`, `other-paid`) with [geographic and tier targeting rules](https://launchdarkly.com/docs/home/flags/segments?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=agent_control&utm_content=devrel_agents_tutorial_part2)
- **7 new config variations**: Adds 2 geographic privacy variations (`basic-security`, `strict-security`) to `security-agent` and 5 regional/tier variations (`eu-free`, `eu-paid`, `other-free`, `other-paid`, `international-standard`) to `support-agent`, each with its own `max_tool_calls` limit
- **Ordered [targeting rules](https://launchdarkly.com/docs/home/flags/target?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=agent_control&utm_content=devrel_agents_tutorial_part2)** in `production` that route each user segment to its variation while keeping `supervisor-agent` from Part 1 intact

### Copy and paste this setup prompt

Open your coding assistant in the root of your `devrel-agents-tutorial` clone and paste the following prompt verbatim:

```text
Use the LaunchDarkly MCP server to configure the Part 2 multi-agent targeting matrix in project `multi-agent-chatbot` (environment `production`). Read the exact variation `instructions` strings from `configs/ai_config_manifest.yaml` in this repo and preserve every resource created in Part 1 (`supervisor-agent`, `supervisor-basic`, `pii-detector`, `rag-search-enhanced`, `search_v2`, and `reranking`).

1. Create 3 new AI tools in project `multi-agent-chatbot` (skip `search_v2` and `reranking`, which already exist):
   - key: `search_v1`
     description: "Simple keyword search through knowledge base"
     schema: {"type": "object", "properties": {"query": {"type": "string", "description": "Search query for keyword matching"}, "top_k": {"type": "number", "description": "Number of results to return"}}, "required": ["query"], "additionalProperties": false}
   - key: `arxiv_search`
     description: "Search academic papers from ArXiv database"
     schema: {"type": "object", "properties": {"query": {"type": "string", "description": "Search query for academic papers"}, "max_results": {"type": "number", "description": "Maximum number of papers to return"}}, "required": ["query"], "additionalProperties": false}
   - key: `openalex_search`
     description: "Search OpenAlex for scholarly works and citation counts"
     schema: {"type": "object", "properties": {"query": {"type": "string", "description": "Search query for scholarly works"}}, "required": ["query"], "additionalProperties": false}

2. Create 4 segments in project `multi-agent-chatbot`, environment `production`, and add 1 rule to each segment combining two `user` context clauses (ANDed). Use EU country list `["DE", "FR", "ES", "IT", "NL", "BE", "AT", "PL", "PT", "GR", "CZ", "HU", "SE", "DK", "FI"]`:
   - `eu-free` (name `Eu Free`): `country` in EU list (`negate: false`) AND `plan` in `["free"]` (`negate: false`)
   - `eu-paid` (name `Eu Paid`): `country` in EU list (`negate: false`) AND `plan` in `["paid"]` (`negate: false`)
   - `other-free` (name `Other Free`): `country` in EU list (`negate: true`) AND `plan` in `["free"]` (`negate: false`)
   - `other-paid` (name `Other Paid`): `country` in EU list (`negate: true`) AND `plan` in `["paid"]` (`negate: false`)

3. Add 2 new variations to AI config `security-agent` (do not modify or delete `pii-detector`), copying each variation's exact `instructions` from `configs/ai_config_manifest.yaml`:
   - variationKey: `basic-security`, variationName: `Basic Security`, modelConfigKey: `Anthropic.claude-haiku-5-5`, modelName: `claude-haiku-5-5`, parameters: `{"max_tool_calls": 1}`
   - variationKey: `strict-security`, variationName: `Strict Security`, modelConfigKey: `Mistral.mistral-small-latest`, modelName: `mistral-small-latest`, parameters: `{"max_tool_calls": 1}`

4. Add 5 new variations to AI config `support-agent` (do not modify or delete `rag-search-enhanced`), copying each variation's exact `instructions` from `configs/ai_config_manifest.yaml` and attaching tools at `version: 1`:
   - variationKey: `eu-free`, variationName: `Eu Free`, modelConfigKey: `Anthropic.claude-haiku-5-5`, modelName: `claude-haiku-5-5`, tools: `[search_v1]`, parameters: `{"max_tool_calls": 3, "max_cost_per_session": 0.10, "privacy_mode": "strict"}`
   - variationKey: `eu-paid`, variationName: `Eu Paid`, modelConfigKey: `Anthropic.claude-sonnet-5-5`, modelName: `claude-sonnet-5-5`, tools: `[search_v1, search_v2, reranking, arxiv_search, openalex_search]`, parameters: `{"max_tool_calls": 20, "max_cost_per_session": 10.00, "privacy_mode": "strict"}`
   - variationKey: `other-free`, variationName: `Other Free`, modelConfigKey: `OpenAI.gpt-6-luna`, modelName: `gpt-6-luna`, tools: `[search_v1]`, parameters: `{"max_tool_calls": 3, "max_cost_per_session": 0.10, "privacy_mode": "standard"}`
   - variationKey: `other-paid`, variationName: `Other Paid`, modelConfigKey: `OpenAI.gpt-6.2-sol`, modelName: `gpt-6.2-sol`, tools: `[search_v1, search_v2, reranking, arxiv_search, openalex_search]`, parameters: `{"max_tool_calls": 20, "max_cost_per_session": 10.00, "privacy_mode": "standard"}`
   - variationKey: `international-standard`, variationName: `International Standard`, modelConfigKey: `Anthropic.claude-haiku-5-5`, modelName: `claude-haiku-5-5`, tools: `[search_v1, search_v2, reranking]`, parameters: `{"max_tool_calls": 5, "max_cost_per_session": 0.50}`

5. Update targeting in `production` (`on: true`) with `segmentMatch` rules (`contextKind: ""`) in this exact order (Rule 1 through Rule 4):
   - `security-agent`:
     - Rule 1: segment `eu-free` -> `strict-security`
     - Rule 2: segment `eu-paid` -> `strict-security`
     - Rule 3: segment `other-free` -> `basic-security`
     - Rule 4: segment `other-paid` -> `basic-security`
     - Fallthrough (default rule): `basic-security`
   - `support-agent`:
     - Rule 1: segment `eu-free` -> `eu-free`
     - Rule 2: segment `eu-paid` -> `eu-paid`
     - Rule 3: segment `other-free` -> `other-free`
     - Rule 4: segment `other-paid` -> `other-paid`
     - Fallthrough (default rule): `international-standard`
   - Leave `supervisor-agent` targeting unchanged (`supervisor-basic` fallthrough).

6. Fetch `security-agent` and `support-agent` targeting in `production` to verify all variations, attached tools, segments, and rules are active.
```

**In your LaunchDarkly dashboard**, navigate to your `multi-agent-chatbot` project to verify:

1. **Agent management > Agents**: Three configs (`supervisor-agent`, `security-agent`, `support-agent`) with new variations and ordered segment rules (`Rule 1` through `Rule 4`)
2. **Feature management > Segments**: Four segments (`eu-free`, `eu-paid`, `other-free`, `other-paid`)
3. **Agent management > Library**: Five tools total (`search_v1`, `search_v2`, `reranking`, `arxiv_search`, `openalex_search`)

**Troubleshooting Common Issues**:

❌ **LaunchDarkly MCP tools aren't visible or return an authorization error**
- Open your editor's MCP settings (`https://mcp.launchdarkly.com/mcp`) and click **Connect** (or run `/mcp` in Claude Code) to complete the browser OAuth sign-in
- Ensure your LaunchDarkly member role has write access to **Agent management** (`ai-configs`) and **Feature management** (`flags` / segments)

❌ **Error: "AI Config 'security-agent' not found"**
- Ensure you completed [Part 1](README.md) with exact naming requirements (`multi-agent-chatbot`, `supervisor-agent`, `security-agent`, `support-agent`)

## Step 3: See How Smart Segmentation Works (2 minutes)

Here's how the smart segmentation works:

**By Region:**
- **EU users**: Mistral for security processing + Claude for support (privacy + compliance)
- **Non-EU users**: Claude for security + GPT for support (cost optimization)
- **All users**: Claude for supervision and workflow orchestration

**By Business Tier:**
- **Free users**: Basic search tools (`search_v1`)
- **Paid users**: Full research capabilities (`search_v1`, `search_v2`, `reranking`, `arxiv_search`, `openalex_search`)

> **Note — AWS Bedrock per-segment inference regions:** On the **AWS Bedrock** path (`AUTH_METHOD=sso`), LaunchDarkly's model catalog includes regional cross-region inference profiles such as `Bedrock.eu.anthropic.claude-sonnet-5-5`, `Bedrock.eu.anthropic.claude-haiku-5-5`, and `Bedrock.us.anthropic.claude-sonnet-5-5`. Selecting `eu.anthropic.*` on EU variations and `us.anthropic.*` on non-EU variations routes each request's `bedrock-runtime` client to the matching AWS geographic partition (`eu-central-1` vs `us-east-1`) from a single deployment.

## Step 4: Test Segmentation with Script (2 minutes)

The included test script simulates real user scenarios across all segments, verifying that your targeting rules work correctly. It sends actual API requests to your system and confirms each user type gets the right model, tools, and behavior.

First, start your system:

```bash
# Terminal 1: Start the backend
uv run uvicorn api.main:app --reload --port 8000

# Terminal 2: Run the test script
uv run python api/segmentation_test.py
```

**Expected test output:**
```bash
🚀 COMPREHENSIVE TUTORIAL 2 SEGMENTATION TESTS
Testing Geographic + Business Tier Targeting Matrix
======================================================================

🔄 Running: EU Paid → Claude Sonnet + Full MCP Tools

============================================================
🧪 TESTING: DE paid user (ID: user_eu_paid_001)
============================================================
📊 SUPPORT AGENT:
   Model: claude-sonnet-5-5 (expected: claude-sonnet-5-5) ✅
   Variation: eu-paid (expected: eu-paid) ✅
   Tools: ['search_v1', 'search_v2', 'reranking', 'arxiv_search', 'openalex_search'] ✅
   Expected: ['search_v1', 'search_v2', 'reranking', 'arxiv_search', 'openalex_search']
   MCP Tools: Yes (should be: Yes) ✅

📝 RESPONSE:
   Length: 697 chars
   Tools Called: []
   Preview: Your message came through as "[Message withheld: the security check failed]", so I didn't receive yo...

🎯 RESULT: ✅ PASSED

🔄 Running: EU Free → Claude Haiku + Basic Tools

============================================================
🧪 TESTING: DE free user (ID: user_eu_free_001)
============================================================
📊 SUPPORT AGENT:
   Model: claude-haiku-5-5 (expected: claude-haiku-5-5) ✅
   Variation: eu-free (expected: eu-free) ✅
   Tools: ['search_v1'] ✅
   Expected: ['search_v1']
   MCP Tools: No (should be: No) ✅

📝 RESPONSE:
   Length: 258 chars
   Tools Called: []
   Preview: I didn't receive your message. It was withheld because a security check failed, so I can't see what ...

🎯 RESULT: ✅ PASSED

🔄 Running: US Paid → GPT-6.2 Sol + Full MCP Tools

============================================================
🧪 TESTING: US paid user (ID: user_other_paid_001)
============================================================
📊 SUPPORT AGENT:
   Model: gpt-6.2-sol (expected: gpt-6.2-sol) ✅
   Variation: other-paid (expected: other-paid) ✅
   Tools: ['search_v1', 'search_v2', 'reranking', 'arxiv_search', 'openalex_search'] ✅
   Expected: ['search_v1', 'search_v2', 'reranking', 'arxiv_search', 'openalex_search']
   MCP Tools: Yes (should be: Yes) ✅

📝 RESPONSE:
   Length: 374 chars
   Tools Called: []
   Preview: What question or decision should the documentation research help you answer? Share the topic, any re...

🎯 RESULT: ✅ PASSED

🔄 Running: US Free → GPT-6 Luna + Basic Tools

============================================================
🧪 TESTING: US free user (ID: user_other_free_001)
============================================================
📊 SUPPORT AGENT:
   Model: gpt-6-luna (expected: gpt-6-luna) ✅
   Variation: other-free (expected: other-free) ✅
   Tools: ['search_v1'] ✅
   Expected: ['search_v1']
   MCP Tools: No (should be: No) ✅

📝 RESPONSE:
   Length: 78 chars
   Tools Called: []
   Preview: Of course. What documentation topic or question would you like me to research?...

🎯 RESULT: ✅ PASSED

======================================================================
📊 FINAL RESULTS
======================================================================
✅ PASSED: 4/4
❌ FAILED: 0/4

🎉 ALL TESTS PASSED! LaunchDarkly targeting is working correctly.
   • Geographic segmentation: Working
   • Business tier routing: Working
   • Model assignment: Working
   • Tool configuration: Working
   • MCP integration: Working

🔗 Next: Test manually in UI at http://localhost:8501
```

This confirms your targeting matrix is working correctly across all user segments!

The test checks routing, not answers. Its query contains PII, so it goes through the security agent first. If Mistral's free tier rate limits the EU security agent (look for `SECURITY ERROR: ... 429` in the server logs), the security check fails closed: the support agent receives `[Message withheld: the security check failed]` instead of your message, as in the EU previews above, and the test still passes.

## Step 5: Experience Segmentation in the Chat UI (3 minutes)

Now let's see your segmentation in action through the user interface. With your backend already running from Step 4, start the UI:

```bash
# Terminal 3: Start the chat interface
uv run streamlit run ui/chat_interface.py --server.port 8501
```

Open http://localhost:8501 and test different user types:

1. **User Dropdown**: In the **Context** left sidebar, switch **User ID** between regions (`eu`, `other`) and plans (`free`, `paid`).
2. **Ask Questions**: Click **OpenAlex Research** or ask "Search for machine learning papers."
3. **Inspect Traces**: Click **`↗ View Trace Waterfall`** below any response (or watch the server logs) to inspect which variation, model, and tools ran for that user.
4. **Verify Routing**: EU users get Mistral for security. Other users get Claude Haiku for security and GPT for support. Paid users get MCP tools.

<Frame caption="Select different user types to test segmentation in the chat interface">
![Chat Interface User Selection](screenshots/chat_interface.png)
</Frame>

## What's Next: Part 3 Preview

**In Part 3**, we'll prove what actually works using controlled A/B experiments:

### **Set up Easy Experiments**
- **Tool Implementation Test**: Compare search_v1 vs search_v2 on identical models to measure search quality impact
- **Model Efficiency Analysis**: Test models with the same full tool stack to measure tool-calling precision and cost

### **Real Metrics You'll Track**
- **User satisfaction**: thumbs up/down feedback
- **Tool call efficiency**: average number of tools used per successful query
- **Token cost analysis**: cost per query across different model configurations
- **Response latency**: performance impact of security and tool variations

Instead of guessing which configurations work better, you'll have data proving which tool implementations provide value, which models use tools more efficiently, and what security enhancements actually costs in performance.

## The Path Forward

You've built something powerful: a multi-agent system that adapts to users by design. More importantly, you've proven that sophisticated AI applications don't require repeated deployments; they require smart configuration.

This approach scales beyond tutorials. Whether you're serving 100 users or 100,000, the same targeting principles apply: segment intelligently, configure dynamically, and let data guide decisions instead of assumptions.

## Related tutorials

- [Build a LangGraph multi-agent system in 20 minutes with LaunchDarkly AI configs](https://launchdarkly.com/docs/tutorials/agents-langgraph?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=agent_control&utm_content=devrel_agents_tutorial_part2) - Part 1: the multi-agent system this tutorial layers targeting on top of
- [Prove LangGraph agent ROI with LaunchDarkly A/B experiments](https://launchdarkly.com/docs/guides/experimentation/ai-experiments-roi?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=agent_control&utm_content=devrel_agents_tutorial_part2) - Part 3: A/B test the targeted variations you just built
- [Use LaunchDarkly Agent Skills in Claude Code and Cursor](https://launchdarkly.com/docs/tutorials/agent-skills-quickstart?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=agent_control&utm_content=devrel_agents_tutorial_part2) - Generate the agent and targeting configurations from natural-language prompts
- [Benchmark LangGraph, Strands, OpenAI Agents, and Google ADK on the same agent graph](https://launchdarkly.com/docs/tutorials/agent-graph-experiments?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=agent_control&utm_content=devrel_agents_tutorial_part2) - Compare four orchestrators on latency and token usage over one LaunchDarkly agent graph
- [Beyond n8n for workflow automation: agent graphs as your universal agent harness](https://launchdarkly.com/docs/tutorials/agent-graphs?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=agent_control&utm_content=devrel_agents_tutorial_part2) - Combine targeting with visual graph topology and per-node monitoring
- [Evaluate RAG agent answers offline with LLM-as-a-judge in LaunchDarkly](https://launchdarkly.com/docs/tutorials/offline-evals?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=agent_control&utm_content=devrel_agents_tutorial_part2) - Validate each targeted variation against a reference dataset before rollout

---
*Questions? Issues? Reach out at `aiproduct@launchdarkly.com` or open an issue in the [GitHub repo](https://github.com/launchdarkly-labs/devrel-agents-tutorial).*
