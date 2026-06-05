"""
Sidebar component for provider settings
"""

import os
import streamlit as st


def detect_available_providers() -> dict[str, bool]:
    """Detect which LLM providers have credentials configured"""
    return {
        "anthropic": bool(os.environ.get("ANTHROPIC_API_KEY")),
        "bedrock": bool(os.environ.get("AWS_ACCESS_KEY_ID") or os.environ.get("AWS_PROFILE")),
        "openai": bool(os.environ.get("OPENAI_API_KEY")),
        "groq": bool(os.environ.get("GROQ_API_KEY")),
    }


def get_default_model(provider: str) -> str:
    """Get default model for each provider"""
    defaults = {
        "anthropic": "claude-sonnet-4-20250514",
        "bedrock": "openai.gpt-oss-120b-1:0",
        "openai": "gpt-4-turbo-preview",
        "groq": "openai/gpt-oss-120b",
        "mock": "mock",
    }
    return defaults.get(provider, "")


def render_provider_settings():
    """Render provider settings in sidebar"""
    st.sidebar.header("LLM Provider Settings")

    available = detect_available_providers()
    available_list = [k for k, v in available.items() if v]

    # Provider selection
    provider_options = ["auto"] + available_list + ["mock"]
    provider_labels = {
        "auto": "Auto-detect",
        "anthropic": "Anthropic Claude",
        "bedrock": "AWS Bedrock",
        "openai": "OpenAI",
        "groq": "Groq",
        "mock": "Mock (Testing)",
    }

    current_idx = 0
    if st.session_state.get("provider") in provider_options:
        current_idx = provider_options.index(st.session_state.provider)

    selected = st.sidebar.selectbox(
        "Provider",
        provider_options,
        index=current_idx,
        format_func=lambda x: provider_labels.get(x, x),
    )
    st.session_state.provider = selected

    # Show detected provider for auto
    if selected == "auto":
        if available_list:
            detected = available_list[0]
            st.sidebar.caption(f"Will use: {provider_labels.get(detected, detected)}")
        else:
            st.sidebar.caption("Will use: Mock (no credentials found)")

    # Model selection (for non-auto)
    if selected not in ["auto", "mock"]:
        default_model = get_default_model(selected)
        model = st.sidebar.text_input(
            "Model ID",
            value=st.session_state.get("model") or default_model,
            help="Leave blank for default",
        )
        st.session_state.model = model

    # Region for Bedrock
    if selected == "bedrock":
        region = st.sidebar.text_input(
            "AWS Region",
            value=st.session_state.get("region", "us-east-1"),
        )
        st.session_state.region = region

    # Show credential status
    st.sidebar.divider()
    st.sidebar.caption("Credential Status:")
    for provider, has_creds in available.items():
        icon = "✅" if has_creds else "❌"
        st.sidebar.caption(f"{icon} {provider_labels.get(provider, provider)}")
