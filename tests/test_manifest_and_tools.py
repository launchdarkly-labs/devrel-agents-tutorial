"""Reference manifest validation, MCP parameter stripping, and dynamic tool schema coercion."""
from pathlib import Path
import yaml


def test_ai_config_manifest_declares_expected_segments_tools_and_variations():
    manifest = yaml.safe_load(Path("configs/ai_config_manifest.yaml").read_text())
    project = manifest["project"]
    assert project["key"] == "multi-agent-chatbot"

    segment_keys = [s["key"] for s in project["segment"]]
    assert segment_keys == ["eu-free", "eu-paid", "other-free", "other-paid"]

    tool_keys = [t["key"] for t in project["tool"]]
    assert tool_keys == ["search_v1", "search_v2", "reranking", "arxiv_search", "openalex_search"]

    configs = {c["key"]: c for c in project["ai_config"]}
    assert set(configs) == {"supervisor-agent", "security-agent", "support-agent"}
    assert [v["key"] for v in configs["security-agent"]["variations"]] == ["basic-security", "strict-security"]
    assert [v["key"] for v in configs["support-agent"]["variations"]] == [
        "eu-free",
        "eu-paid",
        "other-free",
        "other-paid",
        "international-standard",
    ]


def test_create_chat_model_strips_app_only_variation_parameters(monkeypatch):
    import agents.ld_agent_helpers as helpers

    forwarded = {}
    monkeypatch.setattr(helpers, "init_chat_model", lambda **kw: forwarded.update(kw) or "llm")

    helpers.create_chat_model(
        "OpenAI",
        "gpt-6.2-sol",
        None,
        {
            "temperature": 0.2,
            "tools": [{"name": "search_v1"}],
            "max_tool_calls": 20,
            "max_cost_per_session": 10.0,
            "privacy_mode": "standard",
        },
    )
    assert forwarded == {
        "model": "gpt-6.2-sol",
        "model_provider": "openai",
        "temperature": 0.2,
        "use_responses_api": True,
    }


def test_dynamic_tools_accept_integer_top_k_and_string_rerank_results(monkeypatch):
    from tools_impl.dynamic_tool_factory import _create_dynamic_reranking_tool, _create_dynamic_search_v2
    import tools_impl.search_v2 as search_v2_mod

    seen = {}

    def fake_run(self, query, top_k=3, **kwargs):
        seen["top_k"] = top_k
        return f"hit:{query}:{top_k}"

    monkeypatch.setattr(search_v2_mod.SearchToolV2, "_run", fake_run)

    search_tool = _create_dynamic_search_v2(
        {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "top_k": {"type": "integer"},
            },
            "required": ["query"],
        }
    )
    assert search_tool.invoke({"query": "reinforcement learning", "top_k": None}) == "hit:reinforcement learning:3"
    assert seen["top_k"] == 3

    rerank_tool = _create_dynamic_reranking_tool(
        {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "results": {"type": "array"},
            },
            "required": ["query"],
        }
    )
    out = rerank_tool.invoke({"query": "policy gradient", "results": ["doc about policy gradient", "other doc"]})
    assert "BM25 reranked results" in out
    assert "No search results found" in rerank_tool.invoke({"query": "policy gradient"})
