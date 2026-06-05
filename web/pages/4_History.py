"""
History Page - Browse past analyses
"""

import streamlit as st
import json
import sys
from pathlib import Path
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

# Import auth and database
sys.path.insert(0, str(Path(__file__).parent.parent))
from auth import require_auth, render_user_info, get_current_user_id
from database import get_db
from repository import AnalysisRepository, TranscriptRepository

st.set_page_config(
    page_title="History - autowafr",
    page_icon="📚",
    layout="wide",
)

# Auth check
render_user_info()
require_auth()

st.title("📚 Analysis History")

user_id = get_current_user_id()

# Get analysis history - process everything inside the session
analysis_data = []
transcript_data = []
stats = {}

try:
    with get_db() as session:
        repo = AnalysisRepository(session)
        analyses = repo.get_by_user(user_id, limit=50)
        stats = repo.get_summary_stats(user_id)

        # Convert to dictionaries while session is open
        for analysis in analyses:
            high_risk = sum(pa.high_risk_count for pa in analysis.pillar_analyses)
            medium_risk = sum(pa.medium_risk_count for pa in analysis.pillar_analyses)

            pillar_info = []
            for pa in analysis.pillar_analyses:
                pillar_info.append({
                    "pillar_code": pa.pillar_code,
                    "pillar_name": pa.pillar_name,
                    "coverage_score": pa.coverage_score,
                    "high_risk_count": pa.high_risk_count,
                    "medium_risk_count": pa.medium_risk_count,
                })

            analysis_data.append({
                "id": analysis.id,
                "workload_name": analysis.workload_name,
                "created_at": analysis.created_at,
                "total_questions": analysis.total_questions,
                "questions_answered": analysis.questions_answered,
                "executive_summary": analysis.executive_summary,
                "high_risk": high_risk,
                "medium_risk": medium_risk,
                "coverage_score": analysis.coverage_report.overall_coverage_score if analysis.coverage_report else 0,
                "recommendation": analysis.coverage_report.recommendation if analysis.coverage_report else "",
                "pillar_info": pillar_info,
            })

        # Get transcripts
        t_repo = TranscriptRepository(session)
        transcripts = t_repo.get_by_user(user_id, limit=20)
        for t in transcripts:
            transcript_data.append({
                "id": t.id,
                "source_file": t.source_file,
                "word_count": t.word_count,
                "created_at": t.created_at,
            })

except Exception as e:
    st.error(f"Could not load history: {e}")

# Summary stats
if stats:
    st.subheader("Summary Statistics")
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Analyses", stats.get("total_analyses", 0))
    with col2:
        st.metric("High Risk Items", stats.get("total_high_risk", 0))
    with col3:
        st.metric("Medium Risk Items", stats.get("total_medium_risk", 0))
    with col4:
        avg_cov = stats.get("avg_coverage", 0)
        st.metric("Avg Coverage", f"{avg_cov:.0%}")

st.divider()

# Analysis list
if not analysis_data:
    st.info("No analyses yet. Upload a transcript and run an analysis to get started.")
    st.page_link("pages/1_Upload.py", label="Upload Transcript", icon="📤")
else:
    st.subheader(f"Recent Analyses ({len(analysis_data)})")

    for analysis in analysis_data:
        high_risk = analysis["high_risk"]
        medium_risk = analysis["medium_risk"]

        # Determine status color
        if high_risk > 0:
            status_icon = "🔴"
        elif medium_risk > 0:
            status_icon = "🟡"
        else:
            status_icon = "🟢"

        # Format date
        date_str = analysis["created_at"].strftime("%Y-%m-%d %H:%M") if analysis["created_at"] else "Unknown"

        with st.expander(f"{status_icon} {analysis['workload_name']} - {date_str}"):
            # Summary row
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Questions", analysis["total_questions"])
            with col2:
                st.metric("Answered", analysis["questions_answered"])
            with col3:
                st.metric("High Risk", high_risk)
            with col4:
                st.metric("Medium Risk", medium_risk)

            # Coverage info
            st.markdown(f"**Coverage:** {analysis['coverage_score']:.0%}")
            if analysis["recommendation"]:
                st.caption(analysis["recommendation"])

            # Executive summary
            if analysis["executive_summary"]:
                st.markdown("**Summary:**")
                summary = analysis["executive_summary"]
                st.text(summary[:500] + "..." if len(summary) > 500 else summary)

            # Pillar breakdown
            if analysis["pillar_info"]:
                st.markdown("**Pillar Results:**")
                pillar_table = []
                for pa in analysis["pillar_info"]:
                    pillar_table.append({
                        "Pillar": f"{pa['pillar_code']}: {pa['pillar_name']}",
                        "Coverage": f"{pa['coverage_score']:.0%}",
                        "High Risk": pa["high_risk_count"],
                        "Medium Risk": pa["medium_risk_count"],
                    })

                import pandas as pd
                st.dataframe(pd.DataFrame(pillar_table), use_container_width=True, hide_index=True)

            # Actions
            st.divider()
            col1, col2, col3 = st.columns(3)

            with col1:
                # Load into current session
                if st.button("Load Analysis", key=f"load_{analysis['id']}"):
                    try:
                        with get_db() as session:
                            repo = AnalysisRepository(session)
                            db_analysis = repo.get_by_id(analysis["id"])
                            if db_analysis:
                                result_dc = db_analysis.to_dataclass()
                                st.session_state.analysis_result = result_dc
                                st.session_state.workload_name = analysis["workload_name"]
                                st.session_state.analysis_saved = True
                                st.session_state.current_analysis_id = analysis["id"]

                                if db_analysis.coverage_report:
                                    st.session_state.coverage_report = db_analysis.coverage_report.to_dataclass()

                        st.success("Analysis loaded!")
                        st.page_link("pages/3_Results.py", label="View Results →", icon="📊")
                    except Exception as e:
                        st.error(f"Failed to load: {e}")

            with col2:
                # Download JSON
                if st.button("📄 Download JSON", key=f"json_{analysis['id']}"):
                    try:
                        with get_db() as session:
                            repo = AnalysisRepository(session)
                            db_analysis = repo.get_by_id(analysis["id"])
                            if db_analysis:
                                result_dc = db_analysis.to_dataclass()
                                json_data = json.dumps(result_dc.to_dict(), indent=2)
                                st.download_button(
                                    label="Click to Download",
                                    data=json_data,
                                    file_name=f"analysis_{analysis['id']}.json",
                                    mime="application/json",
                                    key=f"dl_{analysis['id']}",
                                )
                    except Exception as e:
                        st.error(f"Failed to export: {e}")

            with col3:
                # Delete
                if st.button("🗑️ Delete", key=f"del_{analysis['id']}"):
                    try:
                        with get_db() as session:
                            repo = AnalysisRepository(session)
                            repo.delete(analysis["id"])
                            session.commit()
                        st.success("Deleted!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Delete failed: {e}")

# Transcript history
st.divider()
st.subheader("Transcript History")

if transcript_data:
    for t in transcript_data:
        col1, col2, col3, col4 = st.columns([3, 1, 1, 1])
        with col1:
            st.markdown(f"**{t['source_file']}**")
        with col2:
            st.caption(f"{t['word_count']:,} words")
        with col3:
            st.caption(t["created_at"].strftime("%Y-%m-%d") if t["created_at"] else "")
        with col4:
            if st.button("Load", key=f"load_t_{t['id']}"):
                try:
                    with get_db() as session:
                        repo = TranscriptRepository(session)
                        db_transcript = repo.get_by_id(t["id"])
                        if db_transcript:
                            st.session_state.processed_transcript = db_transcript.to_dataclass()
                            st.session_state.current_transcript_id = t["id"]
                            st.session_state.coverage_report = None
                            st.session_state.analysis_result = None
                    st.success("Transcript loaded!")
                    st.page_link("pages/2_Analysis.py", label="Run Analysis →", icon="🔍")
                except Exception as e:
                    st.error(f"Failed to load: {e}")
else:
    st.caption("No saved transcripts")

# Navigation
st.divider()
st.page_link("pages/1_Upload.py", label="← Upload New Transcript", icon="📤")
