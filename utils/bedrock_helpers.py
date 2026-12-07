"""
Bedrock inference profile utilities.

Resolves regional Bedrock inference profiles and matches bedrock-runtime endpoints
to each variation's geographic partition.
"""
import os

from utils.logger import log_debug, log_student


def is_inference_profile_id(model_id: str) -> bool:
    """Check if model ID is a Bedrock inference profile (has region prefix: us., eu., ap., etc.)."""
    if not model_id:
        return False

    region_prefixes = ('us.', 'us-gov.', 'eu.', 'ap.', 'apac.', 'au.', 'jp.', 'ca.', 'sa.', 'af.', 'me.', 'global.')
    return model_id.startswith(region_prefixes)


def ensure_bedrock_inference_profile(model_id: str, aws_region: str = None) -> str:
    """
    Ensure Bedrock model IDs use regional inference profile format ({region}.anthropic.*).
    """
    if model_id.startswith('claude-'):
        model_id = f"anthropic.{model_id}"

    if is_inference_profile_id(model_id):
        log_debug(f"BEDROCK: Model ID '{model_id}' is already an inference profile")
        return model_id

    region_prefix = os.getenv('BEDROCK_INFERENCE_REGION') or (aws_region or os.getenv('AWS_REGION', 'us-east-1')).split('-')[0]

    if model_id.startswith(('anthropic.', 'amazon.', 'meta.')):
        inference_profile_id = f"{region_prefix}.{model_id}"
        log_student(f"BEDROCK: Using regional inference profile {inference_profile_id}")
        return inference_profile_id

    log_debug(f"BEDROCK: Model ID '{model_id}' format not recognized, using as-is")
    return model_id


def resolve_bedrock_client_region(inference_profile_id: str, default_region: str = "us-east-1") -> str:
    """
    Match the AWS bedrock-runtime regional endpoint to a variation's inference profile prefix.

    Cross-region inference profiles (eu.*, us.*, ap.*/apac.*) must be invoked against a
    bedrock-runtime endpoint inside that geographic partition, allowing a single deployment
    to route EU variations to EU Bedrock endpoints and US variations to US endpoints.
    """
    region = default_region or os.getenv("AWS_REGION", "us-east-1")
    if not inference_profile_id:
        return region
    if inference_profile_id.startswith("eu.") and not region.startswith("eu-"):
        return os.getenv("BEDROCK_EU_REGION", "eu-central-1")
    if inference_profile_id.startswith("us.") and (not region.startswith("us-") or region.startswith("us-gov-")):
        return os.getenv("BEDROCK_US_REGION", "us-east-1")
    if inference_profile_id.startswith(("ap.", "apac.")) and not region.startswith("ap-"):
        return os.getenv("BEDROCK_APAC_REGION", "ap-northeast-1")
    return region
