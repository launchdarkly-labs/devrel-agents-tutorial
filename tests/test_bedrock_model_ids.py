"""With AUTH_METHOD=sso, model names from LaunchDarkly resolve to regional Bedrock inference profiles."""
import pytest

from utils.bedrock_helpers import ensure_bedrock_inference_profile, resolve_bedrock_client_region


@pytest.fixture(autouse=True)
def no_region_override(monkeypatch):
    monkeypatch.delenv("BEDROCK_INFERENCE_REGION", raising=False)


@pytest.mark.parametrize("model_id, aws_region, expected", [
    ("claude-haiku-5-5", "us-east-1", "us.anthropic.claude-haiku-5-5"),
    ("claude-haiku-5-5", "eu-central-1", "eu.anthropic.claude-haiku-5-5"),
    ("anthropic.claude-sonnet-5-5", "us-east-1", "us.anthropic.claude-sonnet-5-5"),
    ("us.anthropic.claude-opus-5-5", "eu-central-1", "us.anthropic.claude-opus-5-5"),
    ("eu.anthropic.claude-sonnet-5-5", "us-east-1", "eu.anthropic.claude-sonnet-5-5"),
    ("global.anthropic.claude-haiku-5-5", "us-east-1", "global.anthropic.claude-haiku-5-5"),
    ("us-gov.anthropic.claude-haiku-5-5", "us-east-1", "us-gov.anthropic.claude-haiku-5-5"),
])
def test_model_ids_become_inference_profiles(model_id, aws_region, expected):
    assert ensure_bedrock_inference_profile(model_id, aws_region) == expected


@pytest.mark.parametrize("profile_id, default_region, expected_region", [
    ("eu.anthropic.claude-sonnet-5-5", "us-east-1", "eu-central-1"),
    ("eu.anthropic.claude-haiku-5-5", "eu-west-1", "eu-west-1"),
    ("us.anthropic.claude-sonnet-5-5", "eu-central-1", "us-east-1"),
    ("global.anthropic.claude-haiku-5-5", "us-east-1", "us-east-1"),
])
def test_per_variation_bedrock_inference_region_routing(profile_id, default_region, expected_region):
    assert resolve_bedrock_client_region(profile_id, default_region) == expected_region
