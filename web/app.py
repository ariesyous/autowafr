"""
autowafr Web UI - Main Entry Point

Run with: streamlit run web/app.py
"""

import streamlit as st
import sys
import os
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
# Add web to path for auth/database imports
sys.path.insert(0, str(Path(__file__).parent))

# Load environment variables from .env file if present
from dotenv import load_dotenv
load_dotenv()

# Import auth module
from auth import is_authenticated, require_auth, render_user_info, get_current_user_name, oidc_auto_login
from database import check_db_connection

st.set_page_config(
    page_title="autowafr - Well-Architected Review Automation",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state for auth
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "user_id" not in st.session_state:
    st.session_state.user_id = None
if "user_email" not in st.session_state:
    st.session_state.user_email = None
if "user_name" not in st.session_state:
    st.session_state.user_name = None

# Initialize session state for app data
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
    st.session_state.region = os.environ.get("AWS_REGION", "us-east-1")

# Track current transcript DB ID
if "current_transcript_id" not in st.session_state:
    st.session_state.current_transcript_id = None

# Render user info in sidebar if authenticated
render_user_info()

# Try OIDC auto-login first (for AWS ALB OIDC authentication)
# Set debug=True to see what headers are being received
oidc_auto_login(debug=os.environ.get("OIDC_DEBUG", "").lower() in ("true", "1", "yes"))

# Require authentication
require_auth()

# Check database connection
db_ok = check_db_connection()
if not db_ok:
    st.warning("Database connection unavailable. Some features may be limited.")

# Main page content
st.title("🏗️ autowafr")
st.subheader("AI-Powered AWS Well-Architected Review Automation")

st.markdown(f"""
Welcome back, **{get_current_user_name()}**!

**autowafr** automates AWS Well-Architected Reviews by analyzing
meeting transcripts and generating coverage analysis, WAT-formatted answers, and professional reports.

### How to Use

1. **Upload** - Upload your meeting transcript(s) and configure settings
2. **Analysis** - Run coverage check and full Well-Architected analysis
3. **Results** - View findings and download reports
4. **History** - Browse past analyses

Use the sidebar to navigate between pages.
""")

# Quick status
st.divider()
st.markdown("### Current Session Status")

col1, col2, col3 = st.columns(3)

with col1:
    if st.session_state.processed_transcript:
        st.success(f"Transcript loaded ({st.session_state.processed_transcript.word_count:,} words)")
    else:
        st.info("No transcript uploaded")

with col2:
    if st.session_state.coverage_report:
        score = st.session_state.coverage_report.overall_coverage_score
        if score >= 0.5:
            st.success(f"Coverage: {score:.0%}")
        elif score >= 0.3:
            st.warning(f"Coverage: {score:.0%}")
        else:
            st.error(f"Coverage: {score:.0%}")
    else:
        st.info("Coverage not checked")

with col3:
    if st.session_state.analysis_result:
        result = st.session_state.analysis_result
        st.success(f"Analysis complete ({len(result.high_risk_items)} high risk)")
    else:
        st.info("Analysis not run")

# Navigation hints
st.divider()
st.markdown("### Quick Navigation")
st.page_link("pages/1_Upload.py", label="Upload Transcripts", icon="1️⃣")
st.page_link("pages/2_Analysis.py", label="Run Analysis", icon="2️⃣")
st.page_link("pages/3_Results.py", label="View Results", icon="3️⃣")
st.page_link("pages/4_History.py", label="Analysis History", icon="4️⃣")
