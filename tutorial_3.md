# Prove LangGraph agent ROI with LaunchDarkly A/B experiments

> Read the published version on [LaunchDarkly Docs](https://launchdarkly.com/docs/guides/experimentation/ai-experiments-roi?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=experimentation&utm_content=devrel_agents_tutorial_part3). _Updated December 2026._

## Overview

This guide explains how to measure and prove the return on investment (ROI) of LangGraph multi-agent model and privacy changes with LaunchDarkly A/B experiments. It shows you how to use statistical analysis to find unexpected performance wins and cost paradoxes.

Imagine a scenario where your CEO asks you "Is the new expensive AI model worth it? And does the enhanced privacy justify the cost?" By the end of this guide, you will be able to answer this question.

You will run two A/B tests that reveal:

- Whether aggressive PII redaction hurts user satisfaction
- Whether Claude Opus 5.5 is worth its premium over GPT-6.2 Sol
- Any other unexpected gains from using the new model

You can use this guide in one of two ways:

- **Just the concepts** (5-minute read): Skip to [About the two experiments](#about-the-two-experiments) to learn the methodology without running code.
- **Full working tutorial** (30 minutes): Follow the complete guide to run your own experiments.

## Prerequisites

If you choose to complete the full tutorial, you need the following prerequisites:

- An active LaunchDarkly project, set up according to the following tutorials:
    - [Build a LangGraph multi-agent system in 20 minutes with LaunchDarkly AI configs](https://launchdarkly.com/docs/tutorials/agents-langgraph?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=experimentation&utm_content=devrel_agents_tutorial_part3)
    - [Target LangGraph agents and MCP tools with LaunchDarkly AI configs](https://launchdarkly.com/docs/tutorials/multi-agent-mcp-targeting?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=experimentation&utm_content=devrel_agents_tutorial_part3)
- Accounts, MCP connection, and API keys configured from Parts 1 and 2:
    - **LaunchDarkly**: Your `multi-agent-chatbot` project and `LD_SDK_KEY` in `.env` from Part 1, plus the **[LaunchDarkly hosted MCP server](https://mcp.launchdarkly.com/mcp)** connected via OAuth in your coding assistant from [Part 2](tutorial_2.md)
    - **OpenAI**: [create an API key at platform.openai.com/api-keys](https://platform.openai.com/api-keys) (`OPENAI_API_KEY`)
    - **Anthropic**: [create an API key at console.anthropic.com/settings/keys](https://console.anthropic.com/settings/keys) (`ANTHROPIC_API_KEY`)
    - **Mistral**: [create a free API key at console.mistral.ai](https://console.mistral.ai/) (`MISTRAL_API_KEY`, used by the `Strict Security` treatment)
    - **OpenAlex MCP**: signed in via `uv run python tools_impl/openalex_auth.py` ([free account at openalex.org/signup](https://openalex.org/signup))

### Agent costs

The agent costs associated with the experiment may cost anywhere from \$5 to \$35. The default walk-through uses Claude Opus 5.5 (premium model) for testing. To reduce costs while still learning the experimentation patterns, swap `Anthropic.claude-opus-5-5` (`claude-opus-5-5`) for the free Mistral model when creating the `claude-opus-treatment` variation in Step 2:

```text
# Default (premium model):
modelConfigKey: Anthropic.claude-opus-5-5
modelName: claude-opus-5-5

# Low-cost alternative (free Mistral Experiment tier):
modelConfigKey: Mistral.mistral-small-latest
modelName: mistral-small-latest
```

This reduces the experiment cost by about \$20. You will still have costs from the control group using GPT-6.2 Sol and other agents in the system.

## How the experiments work

Your AI system will automatically test variations on simulated users, collecting real performance data that flows directly to LaunchDarkly for statistical analysis.

Here's how:

- Traffic simulation generates queries from your knowledge base
- The experiments randomly assign each user to experiment variations
- LaunchDarkly evaluates AI responses for quality and tracks cost and speed
- LaunchDarkly calculates statistical significance automatically

The two experiments can run independently. Users can participate in both, but the results are analyzed separately.

### Methodology 

Our supervisor agent routes PII queries to the security agent, then to support, while clean queries go directly to support. LaunchDarkly tracks metrics at the user level across all agents, which can reveal system-wide effects. 

## About the two experiments

This guide explains how to run two concurrent experiments:

- Security agent analysis
- Premium model value analysis

The experiments are explained below.

### Experiment 1: Security agent analysis

Here is an overview of the first experiment:

- Hypothesis: "Strict security using free Mistral model with aggressive PII redaction will improve performance without harming user experience or significantly increasing system costs."
- Variations (50% each):
    - **Control**: Basic security with Claude Haiku 5.5, including moderate PII redaction
    - **Treatment**: Strict security with Mistral free, including aggressive PII redaction
- Success criteria:
    - Positive feedback rate: stable or improving (not significantly worse)
    - Cost increase: ≤15% with ≥75% confidence
    - Latency increase: ≤3 seconds (don't significantly slow down)
    - Enhanced privacy protection delivered

### Experiment 2: Premium model value analysis

Here is an overview of the second experiment:

- Hypothesis: "Claude Opus 5.5 will justify its premium cost over GPT-6.2 Sol due to its improved feedback rate."
- Variations (50% each):
    - **Control**: GPT-6.2 Sol with full tools (current version)
    - **Treatment**: Claude Opus 5.5 with identical tools
- Success criteria (must meet 90% threshold):
    - ≥15% positive feedback rate improvement by Claude Opus 5.5
    - Cost-value ratio ≥ 0.25 (positive feedback rate gain % ÷ cost increase %)

## Step 1: Set up metrics

This section explains how to configure the metrics needed for your two experiments.

Navigate to **Metrics** in LaunchDarkly and [create two custom metrics](https://launchdarkly.com/docs/home/metrics/create-metrics?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=experimentation&utm_content=devrel_agents_tutorial_part3):

<table class="fern-table">
  <tr>
    <th></th>
    <th>Metric 1</th>
    <th>Metric 2</th>
  </tr>
  <tr>
    <th>Event key</th>
    <td>`$ld:ai:duration:total`</td>
    <td>`$ld:ai:tokens:total`</td>
  </tr>
  <tr>
    <th>Measurement</th>
    <td>Value/size</td>
    <td>Value/size</td>
  </tr>
  <tr>
    <th>Aggregation</th>
    <td>Sum</td>
    <td>Sum</td>
  </tr>
  <tr>
    <th>Definition</th>
    <td>P95, lower is better</td>
    <td>Average, lower is better</td>
  </tr>
  <tr>
    <th>Metric name</th>
    <td>p95_total_user_latency</td>
    <td>average_total_user_tokens</td>
  </tr>
  <tr>
    <th>What it measures</th>
    <td>Response speed</td>
    <td>Token usage</td>
  </tr>
</table>

Expand the sections below to view the full metric setups.

<Accordion title="Click to expand the P95 latency metric setup">

Here is the detailed setup for the P95 latency metric:

<Frame caption="P95 Setup configuration.">
  ![P95 Setup](screenshots/user_duration.png)
</Frame>

</Accordion>

<Accordion title="Click to expand the total tokens metric setup">

Here is the detailed setup for the total tokens metric:

<Frame caption="Tokens configuration.">
  ![Tokens](screenshots/tokens.png)
</Frame>

</Accordion>

In addition to the two custom metrics above, you will use these three [built-in metrics](https://launchdarkly.com/docs/home/metrics/autogen/ai?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=experimentation&utm_content=devrel_agents_tutorial_part3):

<table class="fern-table">
  <tr>
    <th>Metric key</th>
    <td>`ld_autogen__ai-positive-feedback-rate`</td>
    <td>`ld_autogen__ai-negative-feedback-rate`</td>
    <td>`ld_autogen__ai-cost`</td>
  </tr>
  <tr>
    <th>Name</th>
    <th>Positive feedback rate</th>
    <th>Negative feedback rate</th>
    <th>AI Cost</th>
  </tr>
  <tr>
    <th>Type</th>
    <td>Percentage (`$ld:ai:feedback:user:positive`)</td>
    <td>Percentage (`$ld:ai:feedback:user:negative`)</td>
    <td>Average USD (`$ld:ai:cost:total`, lower is better)</td>
  </tr>
  <tr>
    <th>What it measures</th>
    <td>User satisfaction</td>
    <td>User complaints</td>
    <td>Dollar spend per user</td>
  </tr>
</table>

Built-in **`AI Cost`** (`$ld:ai:cost:total`) calculates dollar spend per user directly from each generation's input and output token counts reported by `execute_and_track` and the model pricing in the LaunchDarkly model catalog (for example, GPT-6.2 Sol at \$2/\$10 per million tokens, Claude Opus 5.5 at \$4/\$20, and Claude Haiku 5.5 at \$0.10/\$0.50). If you use a free-tier API key or negotiated enterprise pricing, you can configure custom per-token rates in **Agent management** > **Library**.

## Step 2: Create experiment variations

Use your coding assistant and the [LaunchDarkly hosted MCP server](https://launchdarkly.com/docs/home/getting-started/mcp-hosted?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=experimentation&utm_content=devrel_agents_tutorial_part3) connected in Part 2 to add the `claude-opus-treatment` variation to `support-agent`:

```text
Use the LaunchDarkly MCP server to add a new variation to AI config `support-agent` in project `multi-agent-chatbot` (keep all existing variations and targeting rules unchanged, matching `other-paid` on tools, parameters, and instructions so the model is the single variable under test):
- variationKey: `claude-opus-treatment`
- variationName: `Claude Opus 5.5 Treatment`
- modelConfigKey: `Anthropic.claude-opus-5-5`
- modelName: `claude-opus-5-5`
- tools (at version 1): `search_v1`, `search_v2`, `reranking`, `arxiv_search`, `openalex_search`
- parameters: `{"max_tool_calls": 20, "max_cost_per_session": 10.00, "privacy_mode": "standard"}`
- instructions: "You are a premium research specialist with access to comprehensive RAG tools: search_v1 (basic search), search_v2 (semantic vector search), reranking (BM25 relevance scoring), arxiv_search (academic papers), and openalex_search (scholarly works with citation counts). When search results are available, prioritize information from those results over your general knowledge. Provide comprehensive, well-researched responses with source attribution from external databases and academic sources."
```

This creates the `claude-opus-treatment` variation for the "Premium model value analysis" experiment. To verify it was created, open your `support-agent` config in LaunchDarkly. You should see `claude-opus-treatment` alongside your existing variations. The "Security agent analysis" experiment uses your existing `basic-security` and `strict-security` variations, and both experiments run on the `other-paid` segment rule (`Rule 4`).

## Step 3: Configure the security agent experiment

In the left navigation, expand **Agents**, then select **Configs**, then open **security-agent**. In the right navigation, click the plus **+** sign next to **Experiments** to create a new experiment.

Here is how to set up your experiment:

- **Name:** Security level
- **Hypothesis:** "Strict security using free Mistral model with aggressive PII redaction will improve performance without harming user experience or significantly increasing system costs."
- **Randomize by:** `user`
- **Metrics:** Click "Select metrics or metric groups" and add:
    - `Positive feedback rate`: Select first to set as **Primary**
    - `Negative feedback rate`
    - `p95_total_user_latency`
    - `AI Cost` (`ld_autogen__ai-cost`)
- **Flag or AI config**: security-agent
**Targeting rule:** Rule 4
    - This configures `If Context` > `is in Segment` then `Other Paid`
- **Variations served outside of this experiment:** `Basic Security`
- **Sample size:** Set to `100%` of users in this experiment
- **Variations split:** Click "Edit" and configure:
    - `pii-detector`: `0%`
    - `Basic Security`: `50%`
    - `Strict Security`: `50%`
    - To set these percentages, first scroll down to the **Control** field and set `Basic Security` as the control variation, otherwise you won't be able to allocate 50% traffic to it.
- **Control:** `Basic Security`
- **Statistical approach:** `Bayesian`
- **Threshold:** `90%`

Click **Save**, then click **Start experiment**.

You may see a "Health warning" indicator after starting the experiment. This is normal and expected when no variations have been exposed yet. The warning will clear after your experiment starts receiving traffic and data begins flowing.

<Frame caption="Security Agent Experiment Configuration.">
  ![Security agent experiment configuration](screenshots/security_level.png)
</Frame>

## Step 4: Configure the premium model experiment

In the left navigation, expand **Agents**, then select **Configs**, then open **support-agent**. In the right navigation, click the plus **+** sign next to **Experiments** to create a new experiment.

Here is how to set up your experiment:

- **Name:** Premium model value analysis
- **Hypothesis:** "Claude Opus 5.5 will justify its premium cost over GPT-6.2 Sol due to its improved feedback rate."
- **Randomize by:** `user`
- **Metrics:** Click "Select metrics or metric groups" and add:
    - `Positive feedback rate`: Select first to set as **Primary**
    - `Negative feedback rate`
    - `p95_total_user_latency`
    - `average_total_user_tokens`
    - `AI Cost` (`ld_autogen__ai-cost`)
- **Flag or AI config**: support-agent
- **Targeting rule:** Rule 4
    - This configures `If Context` > `is in Segment` then `Other Paid`
- **Variations served outside of this experiment:** `other-paid`
- **Sample size:** Set to `100%` of users in this experiment
- **Variations split:** Click "Edit" and configure:
    - `rag-search-enhanced`: `0%`
    - `eu-free`: `0%`
    - `eu-paid`: `0%`
    - `other-free`: `0%`
    - `other-paid`: `50%`
    - `international-standard`: `0%`
    - `claude-opus-treatment`: `50%`
    - To set these percentages, first scroll down to the **Control** field and set `other-paid` as the control variation, otherwise you won't be able to allocate 50% traffic to it.
- **Control:** `other-paid`
- **Statistical approach:** `Bayesian`
- **Threshold:** `90%`

Click **Save**, then click **Start experiment**.

You may see a "Health warning" indicator after starting the experiment. This is normal and expected when no variations have been exposed yet. The warning will clear once your experiment starts receiving traffic and data begins flowing.

<Frame caption="Premium model value analysis experiment configuration.">
  ![Premium model value analysis experiment configuration.](screenshots/premium_model.png)
</Frame>

### Understanding your experiment design

If two independent experiments are running concurrently on the same users, then each user experiences:

- One security variation (`Basic Security` or `Strict Security`)
- One model variation (`Claude Opus 5.5 Treatment` or `Other Paid`)

Random assignment ensures balance, because ~50% of users receive each combination.

## Step 5: Run a traffic generator

Start your backend and generate realistic experiment data. Choose between sequential or concurrent traffic generation.

### Concurrent traffic generator

We recommend this option for large datasets. 

Here is the code for faster experiment data generation with parallel requests:

<CodeBlocks>
<CodeBlock title="Data generation">

```bash
# Start backend API
uv run uvicorn api.main:app --reload --port 8000

# Generate experiment data with 10 concurrent requests (separate terminal)
uv run python -u tools/concurrent_traffic_generator.py --queries 200 --concurrency 10
```

</CodeBlock>
</CodeBlocks>

This configuration includes:

- 200 queries, set by `--queries` (the default is 50).
- 10 concurrent requests running in parallel.
- 15% of queries with PII by default, set by `--pii-percentage`.
- 2000-second timeout (33 minutes) per request to handle MCP tool rate limits.

Runtime depends largely on if you retain MCP tool enablement as these take much longer to complete.

### Sequential traffic generator

We recommend this option for simple, one-at-a-time traffic generation:

<CodeBlocks>
<CodeBlock title="Data generation">

```bash
# Start backend API
uv run uvicorn api.main:app --reload --port 8000

# Generate experiment data sequentially (separate terminal)
uv run python tools/traffic_generator.py --queries 50 --delay 2
```

</CodeBlock>
</CodeBlocks>

What happens during traffic simulation:

1. **Topic generation:** Claude lists reinforcement learning topics from the sample Sutton & Barto textbook in `kb/` (20 for the concurrent generator, 15 for the sequential one)
2. **Query generation:** Each test randomly selects from these topics for diversity
3. **AI-powered evaluation:** Claude judges each response as `positive` (thumbs up), `negative` (thumbs down), or `none` (no rating), and the generator sends positive and negative feedback to the API
4. **Automatic tracking:** All metrics flow to LaunchDarkly in real-time

Here is the output of a short run with `--queries 10 --concurrency 5`. A 200-query run prints the same lines, one per query:

<CodeBlocks>
<CodeBlock title="Data output">

```
🚀 Concurrent Traffic Generator
======================================================================
Queries: 10
Concurrency: 5 parallel requests
Timeout: 2000s (33 minutes) per request
Target: http://localhost:8000
======================================================================

📚 Generating base topics...
✅ Generated 20 base topics
🔄 Generating 10 queries concurrently (15% with PII)...
📝 Generated 10/10 queries...
✅ Generated 10 queries concurrently (2 with PII, 8 clean)

⚡ Sending 10 requests with 5 concurrent workers...

✅ [1/10] Success (13.3s) - other_paid: Hi, I'm Dana Whitfield, a Senior ML Engineer at Brightpath A...
✅ [2/10] Success (18.8s) - other_paid: What's the basic idea behind dynamic programming in reinforc...
✅ [3/10] Success (24.6s) - other_paid: How does SARSA differ from Q-learning in terms of how they u...
✅ [4/10] Success (27.3s) - other_paid: How does value iteration's convergence guarantee depend on t...
✅ [5/10] Success (18.0s) - other_paid: How do Monte Carlo methods differ from temporal difference l...
✅ [6/10] Success (10.4s) - other_paid: What's the basic idea behind dynamic programming in reinforc...
✅ [7/10] Success (37.9s) - other_paid: How does the Dyna-Q algorithm's use of simulated experience ...
✅ [8/10] Success (22.9s) - other_paid: How does on-policy prediction with function approximation di...
✅ [9/10] Success (15.6s) - other_paid: Hi, I'm Sarah Johnson, a Product Manager at Brightwave Analy...
✅ [10/10] Success (32.4s) - other_paid: How does SARSA's on-policy update interact with function app...

======================================================================
✅ COMPLETE
======================================================================
Total time: 1.0 minutes (61s)
Successful: 10/10 (100.0%)
Failed: 0/10 (0.0%)
Average: 6.1s per query (with concurrency)
======================================================================
```

</CodeBlock>
</CodeBlocks>

Relevant performance information includes:

- Most queries complete in 10-60 seconds
- Each `openalex_search` call spends part of your free OpenAlex daily budget of about 500 searches
- Concurrent execution handles slow requests gracefully by continuing with others
- Failed/timeout requests (typically less than 5%) don't affect experiment validity

### Monitor results

Refresh your LaunchDarkly experiment **Results** tabs to see data flowing in. Cost, feedback, latency, and token metrics update automatically as generations complete.

## Interpreting your results

After your experiments have collected data from about 100 users per variation, you'll see results in the LaunchDarkly UI. Here's how to interpret them. The results below come from our October 2025 run, which compared Claude Opus 4 with GPT-4o and used GPT-4o mini as the supervisor, so your numbers will differ:

### Question 1: Security agent analysis

Question: Does enhanced security improve safety without significantly impacting positive feedback rates?

Answer: Not all metrics reach significance at the same rate. In our security experiment we ran over 2,000 more users than the model experiment, turning off the MCP tools and using `--pii-percentage 100` to maximize PII detection.

This is what we found:

- **Latency**: 87% confidence (nearly significant, clear 36% improvement)
- **Cost**: 21% confidence (high variance, needs 5-10x more data)
- **Feedback**: 58% confidence (sparse signal, needs 5-10x more data)

This is normal. Low-variance metrics (latency, tokens) produce results quickly. High-variance metrics (cost, feedback) need massive samples. You may not be able to wait for every metric to hit 90%. Some metrics produce strong signals quickly, but for others, draw conclusions from the data and judgment based on your own experience.

#### Verdict: Deploy strict security

These results show that enhanced privacy is worth the modest cost.

The results tell a compelling story:

- Latency (p95) is approaching significance with 87% confidence that "Strict security" is faster, a win we didn't anticipate.
- Cost per request shows 79% confidence that "Basic security" costs less, or conversely, 21% confidence that "Strict" costs more, also approaching significance. 
- Positive feedback rate remains inconclusive with only 58% confidence that "Strict security" performs better, indicating we need more data to draw conclusions about user satisfaction.

#### The hidden cost paradox

Strict security uses free Mistral for PII detection, yet increases total system cost by 14.6%:

```
Basic Security (Claude Haiku):
- Supervisor: gpt-4o-mini     ~\$0.0001
- Security:   claude-haiku    ~\$0.0003
- Support:    gpt-4o          ~\$0.0242
Total: \$0.0246

Strict Security (Mistral):
- Supervisor: gpt-4o-mini     ~\$0.0001
- Security:   mistral         \$0.0000  (FREE!)
- Support:    gpt-4o          ~\$0.0280  (+15.7%)
Total: \$0.0281 (+14.6%)
```

Why does the support agent cost more? More aggressive PII redaction removes context, forcing the support agent to generate longer, more detailed responses to compensate for the missing information. This demonstrates why system-level experiments matter. Optimizing one agent can inadvertently increase costs downstream.

Decision logic:

```
IF latency increase ≤ 3s
   AND cost increase ≤ 15% AND confidence ≥ 75%
   AND positive_feedback_rate stable or improving
   AND enhanced_privacy_protection = true
THEN deploy_strict_security()
ELSE need_more_data()
```

Conclusion: Deploy strict security. We expected latency to stay within 3 seconds of baseline, but discovered a 36% improvement instead (with 87% confidence). Mistral is significantly faster than Claude Haiku. Combined with enhanced privacy protection, this more than justifies the modest 14.5% cost increase (with 79% confidence). 

At scale, paying ~\$0.004 more per request for significantly better privacy compliance *and* faster responses is a clear win for EU users and privacy-conscious segments.

Here are the results:

<Frame caption="Security level experiment results.">
  ![Security level experiment results](screenshots/security_results.png)
</Frame>

### Question 2: Premium model value analysis

Question: Does Claude Opus 4 justify its premium cost with superior positive feedback rates?

Answer: Reject Claude Opus 4.

The experiment delivered a decisive verdict:

- Positive feedback rate showed a significant failure with 99.5% confidence that GPT-4o is superior.
- Cost per request is approaching significance with 76% confidence that Claude Opus is 33% more expensive, while latency (p95) reached significance with 91% confidence that Claude Opus is **81% slower**.
- The cost-to-value ratio tells the whole story: -1.9x, meaning we're paying 33% more for 64% worse performance, which is a clear case of premium pricing without premium results.

Decision logic:

```
IF positive_feedback_rate increase ≥ 15%
   AND probability_to_beat for positive_feedback_rate ≥ 90%
   AND probability_to_beat for cost ≥ 90%
   AND cost-value ratio increase ≥ .25
THEN deploy_claude_opus()
ELSE keep_current_model()
```

Conclusion: Premium price delivered worse results on every metric across the planned sample window, confirming the decision to keep the baseline model.

GPT-4o dominates on performance and speed and most likely also on cost.

Here are the results:

<Frame caption="Premium model value analysis results.">
  ![Premium model value analysis results](screenshots/premium_results.png)
</Frame>

### What we learned from our experiment data

Here's what we learned running these experiments ourselves:

- Low-variance metrics (latency, tokens) reach significance quickly (~1,000 samples). High-variance metrics (cost, feedback) may need 5,000-10,000+ samples. This isn't a flaw in your experiment but the reality of statistical power. Don't chase 90% confidence on every metric; focus on directional insights for high-variance metrics and statistical proof for low-variance ones.

- Using a free Mistral model for security reduced that agent's cost to \$0, yet increased total system cost by 14.5% because downstream agents had to work harder with reduced context. However, the experiment also revealed an unexpected 36% latency improvement. Mistral is not just free but significantly faster. LaunchDarkly user-level tracking captured both effects, enabling an informed decision: enhanced privacy + faster responses for ~\$0.004 more per request is a worthwhile tradeoff.

- At 87% confidence for latency (as compared to 90% target), the 36% improvement is clear enough for decision-making. Perfect statistical significance is ideal, but 85-89% confidence combined with other positive signals (stable feedback, acceptable cost) can justify deployment when the effect size is large.

## Experiment limitations

We encountered some limitations while running these experiments:

- **Model-as-judge evaluation:** We use Claude to evaluate response quality rather than real users, which represents a limitation of this experimental setup. However, research shows that model-as-judge approaches correlate well with human preferences, as documented in [Anthropic's Constitutional AI paper](https://arxiv.org/abs/2212.08073).

- **Independent experiments:** While random assignment naturally balances security versions across model versions, preventing systematic bias, you cannot analyze interaction effects between security and model choices. If interaction effects are important to your use case, consider running a proper [factorial experiment design](https://en.wikipedia.org/wiki/Factorial_experiment).

- **Statistical confidence:** LaunchDarkly uses [Bayesian statistics](https://launchdarkly.com/docs/home/experimentation/bayesian?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=experimentation&utm_content=devrel_agents_tutorial_part3) to calculate confidence, where 90% confidence means there's a 90% probability the true effect is positive. This is not the same as p-value < 0.10 from [frequentist tests](https://en.wikipedia.org/wiki/Frequentist_inference). We set the threshold at 90%, rather than 95%, to balance false positives versus false negatives, though for mission-critical features you should consider raising the confidence threshold to 95%.

- **Stopping discipline and multiple metrics:** Set a planned sample size or run window before starting, rather than checking results repeatedly and stopping the moment a metric crosses 90% probability to beat control. Tracking four or five metrics per experiment also raises the chance that at least one secondary metric crosses 90% by noise alone, which is why `Positive feedback rate` serves as the single primary decision metric while latency, tokens, and cost act as guardrails.

## Common mistakes you have avoided

Here are common mistakes you avoided, and what you did instead:

<table class="fern-table">
  <tr>
    <th>Mistake&nbsp;you&nbsp;avoided</th>
    <th>What you did instead</th>
  </tr>
  <tr>
    <td>"Let's run the experiment for a week and see"</td>
    <td>"We defined success criteria upfront" (≥15% improvement threshold)</td>
  </tr>
  <tr>
    <td>"We need 90% confidence on every metric to ship"</td>
    <td>"We used 87% confidence and our judgment" (36% latency win was decision-worthy)</td>
  </tr>
  <tr>
    <td>"Let's run experiments until all metrics reach significance"</td>
    <td>"We understood variance" (cost/feedback need 5-10x more data than latency)</td>
  </tr>
  <tr>
    <td>"Agent-level metrics show the full picture"</td>
    <td>"We tracked user-level workflows" (revealed downstream cost increases)</td>
  </tr>
</table>

## What you've accomplished

You've built a data-driven optimization engine with statistical rigor through falsifiable hypotheses and clear success criteria. Your predefined success criteria ensure clear decisions and prevent post-hoc rationalization. Every feature investment now has quantified business impact for ROI justification, and you have a framework for continuous optimization through ongoing measurable experimentation.

Findings from our experiments include:

- **Unexpected discovery**: Free Mistral model is not only \$0 but also significantly faster than Claude Haiku
- **Cost paradox revealed**: "Free" security agent increased total system costs by forcing downstream agents to compensate
- **Premium model failure**: Claude Opus 4 performed 64% worse than GPT-4o despite costing 33% more
- **Sample size reality**: High-variance metrics (cost, feedback) require 5-10x more data than low-variance ones (latency)

## Troubleshooting

This section includes troubleshooting solutions.

### **Long response times (>20 minutes)**

If you see requests taking exceptionally long, check the server logs for `HTTP/1.1 429` errors, which mean an MCP research tool is being rate limited. A large experiment run can use up the free OpenAlex daily budget, after which `openalex_search` calls fail until the next day. The 2000-second timeout handles slow requests gracefully, but if you need faster responses (60-120 seconds typical), consider removing `openalex_search` and `arxiv_search` from tool configurations.

### **Cost metrics not appearing**

If **`AI Cost`** (`ld_autogen__ai-cost`) isn't showing values in LaunchDarkly, verify that each variation's attached model has pricing configured in **Agent management** > **Library** and that requests completed successfully (Look for `TOKENS:` messages in your API logs). Built-in `AI Cost` (`$ld:ai:cost:total`) is computed automatically from token usage when generations succeed.

## Beyond this tutorial: Advanced AI Experimentation patterns

In this guide you ran two experiments:

- **Security‑agent test**: a bundle change, where both prompt/instructions and the model changed.
- **Premium‑model test**: a model‑only change.

AI configs come in two modes: **prompt‑based** (single‑step completions) and **agent‑based** (multi‑step workflows with tools). Below are additional patterns to explore.

### AI config experiments

Experiments you can run entirely in AI configs with no app redeploy include:

- **Prompt and template experiments (prompt‑based or agent instructions):** Duplicate a variation and iterate on system/assistant messages or agent instructions to measure adherence to schema, tone, or qualitative satisfaction. Use LaunchDarkly Experimentation to tie those variations to product metrics.

- **Model‑parameter experiments:** In a single model, vary parameters like `temperature` or `max_tokens`, and optionally add custom parameters you define, for example, an internal `max_tool_calls` or decoding setting, directly on the variation.

- **Tool‑bundle experiments (agent mode or tool‑enabled completions):** Attach/detach reusable tools from the **Tools Library** to compare stacks, such as `search_v2`, a reranker, or MCP‑exposed research tools, across segments. Keep one variable at a time when possible

- **Cost/latency trade‑offs:** Compare "slim" versus "premium" stacks by segment. Track tokens, time‑to‑first‑token, duration, and satisfaction to decide where higher spend is warranted.

Recommendations include:

- Use Experimentation for behavior impact (clicks, task success). Use the **Monitoring** tab for LLM‑level metrics (tokens, latency, errors, satisfaction).
- You can't run a guarded rollout and an experiment on the same flag at the same time. Pick one: guarded rollout for risk‑managed releases, experiment for causal measurement.

### Feature flag experiments

Experiments you can run with feature flags include:

- **Fine‑grained RAG tuning:** k‑values, similarity thresholds, chunking, reranker swaps, and cache policy are typically coded inside your retrieval layer. Expose these as flags or config custom parameters if you want to A/B them.

- **Tool‑routing guardrails:** Fallback flows (for example, retry with a different tool/model on error), escalation rules, or heuristics need logic in your agent/orchestrator. Gate those behaviors behind flags and measure with custom metrics.

- **Safety guardrail calibration:** Moderation thresholds, red‑team prompts, and PII sensitivity levers belong in a dedicated safety service, for example, enterprise as compared to free.

- **Session budget enforcement:** Monitoring will show token costs and usage, but enforcing per‑session or per‑org budgets (denylist, degrade model, or stop‑tooling) requires application logic. Wrap policies in flags before you experiment.

### Targeting and segmentation ideas 

These ideas work with all of the experiment suggestions we listed above:

- Target by plan/tier, geo, device, or org using config targeting rules and percentage rollouts.
- Keep variations narrow, one change per experiment, to avoid confounding. Reserve "bundle" tests for tool‑stack comparisons.

Require statistical evidence before shipping configuration changes. Pair each variation with clear success metrics, then A/B test prompt or tool adjustments and use confidence intervals to confirm improvements. When you introduce the new code paths above, protect them behind feature flags so you can run sequential tests, [multi-armed bandits](https://launchdarkly.com/docs/home/multi-armed-bandits?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=experimentation&utm_content=devrel_agents_tutorial_part3) for faster convergence, or change your [experiment design](https://launchdarkly.com/docs/guides/experimentation/designing-experiments?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=experimentation&utm_content=devrel_agents_tutorial_part3) to understand how prompts, tools, and safety levers interact.

## Conclusion: From chaos to clarity

Across this three-part series, you've transformed from hardcoded AI configurations to a scientifically rigorous, data-driven optimization engine. [Part 1](https://launchdarkly.com/docs/tutorials/agents-langgraph?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=experimentation&utm_content=devrel_agents_tutorial_part3) established your foundation with a dynamic multi-agent [LangGraph](https://langchain-ai.github.io/langgraph/) system controlled by [LaunchDarkly Agent management](https://launchdarkly.com/docs/home/agentcontrol?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=experimentation&utm_content=devrel_agents_tutorial_part3), eliminating the need for code deployments when adjusting AI behavior. [Part 2](https://launchdarkly.com/docs/tutorials/multi-agent-mcp-targeting?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=experimentation&utm_content=devrel_agents_tutorial_part3) added sophisticated targeting with geographic privacy rules, user segmentation by plan tiers, and [MCP (Model Context Protocol)](https://modelcontextprotocol.io/) tool integration for real academic research capabilities. This guide, Part 3, completed your journey with statistical experimentation that proves ROI and guides optimization decisions with mathematical confidence rather than intuition.

You now possess a defensible AI system that adapts to changing requirements, scales across user segments, and continuously improves through measured experimentation. Your stakeholders receive concrete evidence for AI investments, your engineering team deploys features with statistical backing, and your users benefit from optimized experiences driven by real data rather than assumptions. The chaos of ad-hoc AI development has given way to clarity through systematic, scientific product development.

> **Want to know more? Start a trial.**
>
> Your 14-day trial begins as soon as you sign up. Get started in minutes using the in-app Quickstart. You'll discover how easy it is to release, monitor, and optimize your software.
>
> Want to try it out? [Start a trial](https://app.launchdarkly.com/signup).

## Related tutorials

- [Build a LangGraph multi-agent system in 20 minutes with LaunchDarkly AI configs](https://launchdarkly.com/docs/tutorials/agents-langgraph?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=experimentation&utm_content=devrel_agents_tutorial_part3) - Part 1 of this series: build the agent system that the experiments here measure
- [Target LangGraph agents and MCP tools with LaunchDarkly AI configs](https://launchdarkly.com/docs/tutorials/multi-agent-mcp-targeting?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=experimentation&utm_content=devrel_agents_tutorial_part3) - Part 2: add user, geo, and tier targeting before experimenting on it
- [Benchmark LangGraph, Strands, OpenAI Agents, and Google ADK on the same agent graph](https://launchdarkly.com/docs/tutorials/agent-graph-experiments?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=experimentation&utm_content=devrel_agents_tutorial_part3) - Compare four orchestrators on latency and token usage over one LaunchDarkly agent graph
- [Beyond n8n for workflow automation: agent graphs as your universal agent harness](https://launchdarkly.com/docs/tutorials/agent-graphs?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=experimentation&utm_content=devrel_agents_tutorial_part3) - Externalize the multi-agent topology with visual graph builder and per-node metrics
- [Evaluate RAG agent answers offline with LLM-as-a-judge in LaunchDarkly](https://launchdarkly.com/docs/tutorials/offline-evals?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=experimentation&utm_content=devrel_agents_tutorial_part3) - Lock in an offline baseline before running A/B tests
- [Run AgentControl offline evaluations in CI](https://launchdarkly.com/docs/tutorials/aic-cicd?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=experimentation&utm_content=devrel_agents_tutorial_part3) - Gate prompt and retriever changes on pull requests before starting live experiments
- [Evaluate LLM code generation with LLM-as-judge evaluators](https://launchdarkly.com/docs/tutorials/custom-evals-claude-code?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=experimentation&utm_content=devrel_agents_tutorial_part3) - Build custom judges to produce the quality metrics your experiments compare
- [When to add online evals](https://launchdarkly.com/docs/tutorials/when-to-add-online-evals?utm_source=github&utm_medium=sample_repo&utm_campaign=devrel&utm_term=experimentation&utm_content=devrel_agents_tutorial_part3) - Surface the metrics experiments measure with judge-based scoring on live traffic