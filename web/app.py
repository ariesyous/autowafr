"""
autowafr Web UI - Main Entry Point

Run with: streamlit run web/app.py
"""

import streamlit as st
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

st.set_page_config(
    page_title="autowafr - Well-Architected Review Automation",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if "transcripts" not in st.session_state:
    st.session_state.transcripts = []
if "processed_transcript" not in st.session_state:
    st.session_state.processed_transcript = None
if "coverage_report" not in st.session_state:
    st.session_state.coverage_report = None
if "analysis_result" not in st.session_state:
    st.session_state.analysis_result = None
if "workload_name" not in st.session_state:
    st.session_state.workload_name = "Workload"
if "provider" not in st.session_state:
    st.session_state.provider = "auto"
if "model" not in st.session_state:
    st.session_state.model = ""
if "region" not in st.session_state:
    st.session_state.region = "us-east-1"

# Main page content
st.title("🏗️ autowafr")
st.subheader("AI-Powered AWS Well-Architected Review Automation")

st.markdown("""
Welcome to **autowafr** - a tool that automates AWS Well-Architected Reviews by analyzing
meeting transcripts and generating coverage analysis, WAT-formatted answers, and professional reports.

### How to Use

1. **Upload** - Upload your meeting transcript(s) and configure settings
2. **Analysis** - Run coverage check and full Well-Architected analysis
3. **Results** - View findings and download reports

Use the sidebar to navigate between pages.
""")

# Quick status
st.divider()
st.markdown("### Current Session Status")

col1, col2, col3 = st.columns(3)

with col1:
    if st.session_state.processed_transcript:
        st.success(f"✅ Transcript loaded ({st.session_state.processed_transcript.word_count:,} words)")
    else:
        st.info("📄 No transcript uploaded")

with col2:
    if st.session_state.coverage_report:
        score = st.session_state.coverage_report.overall_coverage_score
        if score >= 0.5:
            st.success(f"✅ Coverage: {score:.0%}")
        elif score >= 0.3:
            st.warning(f"⚠️ Coverage: {score:.0%}")
        else:
            st.error(f"❌ Coverage: {score:.0%}")
    else:
        st.info("🔍 Coverage not checked")

with col3:
    if st.session_state.analysis_result:
        result = st.session_state.analysis_result
        st.success(f"✅ Analysis complete ({len(result.high_risk_items)} high risk)")
    else:
        st.info("🔬 Analysis not run")

# Navigation hints
st.divider()
st.markdown("### Quick Navigation")
st.page_link("pages/1_Upload.py", label="📤 Upload Transcripts", icon="1️⃣")
st.page_link("pages/2_Analysis.py", label="🔍 Run Analysis", icon="2️⃣")
st.page_link("pages/3_Results.py", label="📊 View Results", icon="3️⃣")
