"""
Analysis Page - Coverage check and full Well-Architected analysis
"""

import streamlit as st
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from war_orchestrator import WARAutomation, _create_llm_client, _detect_provider
from waf_analyzer import WAFAnalyzer

# Import components
sys.path.insert(0, str(Path(__file__).parent.parent))
from components.sidebar import get_default_model, render_provider_settings
from components.progress import create_progress_callback
from auth import require_auth, render_user_info

st.set_page_config(
    page_title="Analysis - autowafr",
    page_icon="🔍",
    layout="wide",
)

# Auth check
render_user_info()
require_auth()

st.title("🔍 Analysis")

# Render provider settings in sidebar
render_provider_settings()

# Check if transcript is loaded
if not st.session_state.get("processed_transcript"):
    st.warning("No transcript uploaded. Please upload a transcript first.")
    st.page_link("pages/1_Upload.py", label="Go to Upload", icon="📤")
    st.stop()

transcript = st.session_state.processed_transcript

st.markdown(f"""
**Workload:** {st.session_state.workload_name}
**Transcript:** {transcript.source_file} ({transcript.word_count:,} words)
""")

# Initialize automation
automation = WARAutomation()

# Coverage Analysis Section
st.divider()
st.subheader("📊 Coverage Analysis")

# Run coverage check if not already done
if not st.session_state.get("coverage_report"):
    with st.spinner("Analyzing transcript coverage..."):
        coverage = automation.check_coverage(transcript)
        st.session_state.coverage_report = coverage
else:
    coverage = st.session_state.coverage_report

# Display coverage results
col1, col2 = st.columns([1, 2])

with col1:
    # Overall score
    score = coverage.overall_coverage_score
    if score >= 0.5:
        st.success(f"### {score:.0%}\nOverall Coverage")
    elif score >= 0.3:
        st.warning(f"### {score:.0%}\nOverall Coverage")
    else:
        st.error(f"### {score:.0%}\nOverall Coverage")

    # Recommendation
    st.markdown(f"**Recommendation:** {coverage.recommendation}")

with col2:
    # Pillar breakdown chart
    analyzer = automation.analyzer
    pillars = analyzer.get_all_pillars()

    pillar_data = []
    for p in pillars:
        pillar_name = p["name"]
        has_coverage = pillar_name in coverage.pillars_with_coverage
        pillar_data.append({
            "Pillar": f"{p['code']}: {pillar_name}",
            "Coverage": 1.0 if has_coverage else 0.0,
        })

    import pandas as pd
    df = pd.DataFrame(pillar_data)

    st.bar_chart(
        df.set_index("Pillar"),
        height=200,
    )

# Show coverage details
with st.expander("Coverage Details"):
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Pillars with Coverage:**")
        if coverage.pillars_with_coverage:
            for p in coverage.pillars_with_coverage:
                st.markdown(f"- {p}")
        else:
            st.markdown("_None_")

    with col2:
        st.markdown("**Pillars Needing More Info:**")
        if coverage.pillars_without_coverage:
            for p in coverage.pillars_without_coverage:
                st.markdown(f"- {p}")
        else:
            st.markdown("_None_")

    if coverage.missing_topics:
        st.markdown("**Missing Topics (sample):**")
        for topic in coverage.missing_topics[:5]:
            st.markdown(f"- {topic}")

# Full Analysis Section
st.divider()
st.subheader("🔬 Full Well-Architected Analysis")

if st.session_state.get("analysis_result"):
    st.success("Analysis already completed!")
    result = st.session_state.analysis_result

    # Quick summary
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Questions Analyzed", result.total_questions)
    with col2:
        st.metric("High Risk Items", len(result.high_risk_items))
    with col3:
        st.metric("Medium Risk Items", len(result.medium_risk_items))

    st.page_link("pages/3_Results.py", label="View Full Results →", icon="📊")

    if st.button("Re-run Analysis"):
        st.session_state.analysis_result = None
        st.rerun()

else:
    # Show provider info
    provider = st.session_state.provider
    if provider == "auto":
        provider = _detect_provider()

    provider_display = {
        "anthropic": "Anthropic Claude",
        "bedrock": "AWS Bedrock",
        "openai": "OpenAI",
        "groq": "Groq",
        "mock": "Mock (Testing)",
    }

    model = st.session_state.model or get_default_model(provider)

    st.info(f"Will use **{provider_display.get(provider, provider)}** with model: {model}")

    if provider == "mock":
        st.caption("Mock provider returns simulated responses for testing without API calls.")

    # Pillar selection
    all_pillars = automation.analyzer.get_all_pillars()
    pillar_options = {f"{p['code']}: {p['name']}": p['id'] for p in all_pillars}

    selected_pillars = st.multiselect(
        "Pillars to Analyze",
        options=list(pillar_options.keys()),
        default=list(pillar_options.keys()),  # All selected by default
        help="Select which pillars to include in the analysis",
    )

    selected_pillar_ids = [pillar_options[p] for p in selected_pillars] if selected_pillars else None

    # Run analysis button
    if st.button("Run Full Analysis", type="primary", disabled=not selected_pillars):
        # Create LLM client
        try:
            llm_client = _create_llm_client(
                provider=st.session_state.provider if st.session_state.provider != "auto" else None,
                model=st.session_state.model or None,
                region=st.session_state.region,
            )
        except Exception as e:
            st.error(f"Failed to initialize LLM client: {e}")
            st.stop()

        # Progress elements
        progress_bar = st.progress(0)
        status_text = st.empty()

        # Create progress callback
        progress_callback = create_progress_callback(progress_bar, status_text)

        # Run analysis
        try:
            result = automation.run_analysis(
                transcript=transcript,
                coverage=coverage,
                llm_inference_func=llm_client.infer,
                workload_name=st.session_state.workload_name,
                pillars_to_analyze=selected_pillar_ids,
                progress_callback=progress_callback,
            )

            # Complete progress
            progress_bar.progress(1.0)
            status_text.text("Analysis complete!")

            # Store result
            st.session_state.analysis_result = result

            st.success(f"Analysis complete! Found {len(result.high_risk_items)} high risk and {len(result.medium_risk_items)} medium risk items.")

            st.page_link("pages/3_Results.py", label="View Results →", icon="📊")

        except Exception as e:
            st.error(f"Analysis failed: {e}")
            import traceback
            st.code(traceback.format_exc())
