"""
Results Page - View analysis results and download reports
"""

import os
import streamlit as st
import json
import subprocess
import sys
from pathlib import Path
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from war_orchestrator import WARAutomation
from waf_analyzer import RiskLevel, AnswerValue

# Import auth and database
sys.path.insert(0, str(Path(__file__).parent.parent))
from auth import require_auth, render_user_info, get_current_user_id, get_current_user_email
from database import get_db
from repository import AnalysisRepository, WATRepository

st.set_page_config(
    page_title="Results - autowafr",
    page_icon="📊",
    layout="wide",
)

# Auth check
render_user_info()
require_auth()

st.title("📊 Analysis Results")

# Check if analysis is complete
if not st.session_state.get("analysis_result"):
    st.warning("No analysis results available. Please run an analysis first.")
    st.page_link("pages/2_Analysis.py", label="Go to Analysis", icon="🔍")
    st.stop()

result = st.session_state.analysis_result

# Auto-save to database if not already saved
if not st.session_state.get("analysis_saved", False):
    user_id = get_current_user_id()
    transcript_id = st.session_state.get("current_transcript_id")

    try:
        with get_db() as session:
            repo = AnalysisRepository(session)
            db_analysis = repo.create(result, user_id, transcript_id)
            session.commit()
            st.session_state.analysis_saved = True
            st.session_state.current_analysis_id = db_analysis.id
    except Exception as e:
        st.warning(f"Could not save analysis to database: {e}")

# Executive Summary
st.subheader("Executive Summary")
st.markdown(f"**Workload:** {result.workload_name}")
st.text(result.executive_summary)

# Risk Summary
st.divider()
st.subheader("Risk Summary")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Total Questions", result.total_questions)
with col2:
    st.metric("Answered", result.questions_answered)
with col3:
    high_count = len(result.high_risk_items)
    st.metric("High Risk", high_count, delta=None if high_count == 0 else f"-{high_count}", delta_color="inverse")
with col4:
    medium_count = len(result.medium_risk_items)
    st.metric("Medium Risk", medium_count)

# High Risk Items Table
if result.high_risk_items:
    st.markdown("#### High Risk Items")

    high_risk_data = []
    for item in result.high_risk_items:
        high_risk_data.append({
            "Pillar": item.pillar,
            "Question ID": item.question_id,
            "Question": item.question_text[:60] + "..." if len(item.question_text) > 60 else item.question_text,
            "Answer": item.answer.value.upper(),
            "Confidence": f"{item.confidence:.0%}",
        })

    import pandas as pd
    st.dataframe(pd.DataFrame(high_risk_data), use_container_width=True, hide_index=True)

# Medium Risk Items Table
if result.medium_risk_items:
    with st.expander(f"Medium Risk Items ({len(result.medium_risk_items)})"):
        medium_risk_data = []
        for item in result.medium_risk_items:
            medium_risk_data.append({
                "Pillar": item.pillar,
                "Question ID": item.question_id,
                "Question": item.question_text[:60] + "..." if len(item.question_text) > 60 else item.question_text,
                "Answer": item.answer.value.upper(),
                "Confidence": f"{item.confidence:.0%}",
            })

        import pandas as pd
        st.dataframe(pd.DataFrame(medium_risk_data), use_container_width=True, hide_index=True)

# Pillar Details
st.divider()
st.subheader("Pillar Details")

for pillar_analysis in result.pillar_analyses:
    # Determine pillar status icon
    if pillar_analysis.high_risk_count > 0:
        icon = "🔴"
    elif pillar_analysis.medium_risk_count > 0:
        icon = "🟡"
    else:
        icon = "🟢"

    with st.expander(f"{icon} {pillar_analysis.pillar_name} ({pillar_analysis.pillar_code})"):
        # Pillar summary
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Questions", pillar_analysis.questions_total)
        with col2:
            st.metric("Answered", pillar_analysis.questions_answered)
        with col3:
            st.metric("High Risk", pillar_analysis.high_risk_count)
        with col4:
            st.metric("Medium Risk", pillar_analysis.medium_risk_count)

        st.markdown(f"**Coverage:** {pillar_analysis.coverage_score:.0%}")

        # Question details
        for answer in pillar_analysis.answers:
            # Color code by risk
            if answer.risk_level == RiskLevel.HIGH:
                risk_color = "🔴"
            elif answer.risk_level == RiskLevel.MEDIUM:
                risk_color = "🟡"
            elif answer.risk_level == RiskLevel.LOW:
                risk_color = "🟢"
            else:
                risk_color = "⚪"

            with st.container():
                st.markdown(f"**{risk_color} {answer.question_id}:** {answer.question_text}")

                col1, col2, col3 = st.columns([1, 1, 2])
                with col1:
                    st.caption(f"Answer: **{answer.answer.value.upper()}**")
                with col2:
                    st.caption(f"Risk: **{answer.risk_level.value.upper()}**")
                with col3:
                    st.caption(f"Confidence: **{answer.confidence:.0%}**")

                if answer.justification:
                    st.markdown(f"_{answer.justification}_")

                if answer.best_practices_met:
                    st.markdown("Met: " + ", ".join(answer.best_practices_met[:3]))
                if answer.best_practices_gaps:
                    st.markdown("Gaps: " + ", ".join(answer.best_practices_gaps[:3]))

                st.divider()

# Downloads Section
st.divider()
st.subheader("📥 Download Reports")

automation = WARAutomation()
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

col1, col2, col3 = st.columns(3)

with col1:
    # JSON download
    json_data = json.dumps(result.to_dict(), indent=2)
    st.download_button(
        label="📄 Download JSON",
        data=json_data,
        file_name=f"analysis_{timestamp}.json",
        mime="application/json",
    )
    st.caption("Full analysis data in JSON format")

with col2:
    # WAT Text download
    # Generate WAT text
    lines = [
        "=" * 80,
        "WELL-ARCHITECTED TOOL - ANSWER EXPORT",
        f"Workload: {result.workload_name}",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "=" * 80,
        "",
        "Instructions: Use these answers to fill out the Well-Architected Tool.",
        "Copy the answer and notes for each question.",
        "",
    ]

    for pa in result.pillar_analyses:
        lines.append("=" * 80)
        lines.append(f"PILLAR: {pa.pillar_name} ({pa.pillar_code})")
        lines.append("=" * 80)
        lines.append("")

        for answer in pa.answers:
            lines.append("-" * 60)
            lines.append(f"Question ID: {answer.question_id}")
            lines.append(f"Question: {answer.question_text}")
            lines.append("")
            lines.append(f">>> ANSWER: {answer.answer.value.upper()}")
            lines.append(f">>> RISK: {answer.risk_level.value.upper()}")
            lines.append(f">>> CONFIDENCE: {answer.confidence:.0%}")
            lines.append("")
            lines.append("NOTES (copy to WAT):")
            lines.append(answer.notes)
            lines.append("")
            lines.append("JUSTIFICATION:")
            lines.append(answer.justification)
            lines.append("")

            if answer.best_practices_met:
                lines.append("Best Practices Met:")
                for bp in answer.best_practices_met:
                    lines.append(f"  + {bp}")

            if answer.best_practices_gaps:
                lines.append("Best Practices Gaps:")
                for bp in answer.best_practices_gaps:
                    lines.append(f"  - {bp}")

            lines.append("")

    wat_text = "\n".join(lines)

    st.download_button(
        label="📝 Download WAT Text",
        data=wat_text,
        file_name=f"wat_answers_{timestamp}.txt",
        mime="text/plain",
    )
    st.caption("Formatted for Well-Architected Tool")

with col3:
    # DOCX generation
    st.markdown("**DOCX Report**")

    if st.button("Generate DOCX Report"):
        # Save JSON to temp file
        output_dir = Path(__file__).parent.parent.parent / "outputs"
        output_dir.mkdir(exist_ok=True)

        json_path = output_dir / f"analysis_{timestamp}.json"
        with open(json_path, "w") as f:
            json.dump(result.to_dict(), f, indent=2)

        # Run report generator
        report_generator = Path(__file__).parent.parent.parent / "src" / "report_generator.js"

        if report_generator.exists():
            try:
                proc = subprocess.run(
                    ["node", str(report_generator), str(json_path)],
                    capture_output=True,
                    text=True,
                    cwd=str(Path(__file__).parent.parent.parent),
                )

                if proc.returncode == 0:
                    # Find the generated DOCX
                    docx_files = list(output_dir.glob(f"*{timestamp}*.docx"))
                    if not docx_files:
                        # Try to find any recent docx
                        docx_files = sorted(output_dir.glob("*.docx"), key=lambda x: x.stat().st_mtime, reverse=True)

                    if docx_files:
                        docx_path = docx_files[0]
                        with open(docx_path, "rb") as f:
                            docx_data = f.read()

                        st.download_button(
                            label="📥 Download DOCX",
                            data=docx_data,
                            file_name=docx_path.name,
                            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        )
                        st.success("DOCX generated successfully!")
                    else:
                        st.warning("DOCX file not found. Check outputs directory.")
                else:
                    st.error(f"Report generation failed: {proc.stderr}")
            except FileNotFoundError:
                st.error("Node.js not found. Please install Node.js to generate DOCX reports.")
            except Exception as e:
                st.error(f"Error generating report: {e}")
        else:
            st.warning("Report generator not found. DOCX export unavailable.")

    st.caption("Professional Word document report")

# AWS Well-Architected Tool Integration
st.divider()
st.subheader("Push to AWS Well-Architected Tool")

# Import WAT client (lazy import to avoid issues if boto3 not installed)
try:
    from wat_client import WATClient, check_aws_credentials, check_wat_permissions, PushResult
    wat_available = True
except ImportError as e:
    wat_available = False
    st.warning(f"WAT integration not available: {e}")

if wat_available:
    # Check AWS credentials
    aws_configured, aws_error = check_aws_credentials()

    if not aws_configured:
        st.warning(aws_error)
    else:
        # Get existing WAT workloads for this user
        existing_workloads = []
        try:
            with get_db() as session:
                wat_repo = WATRepository(session)
                workloads = wat_repo.get_by_user(get_current_user_id())
                # Convert to dicts while session is open to avoid DetachedInstanceError
                existing_workloads = [
                    {
                        "id": w.id,
                        "workload_id": w.workload_id,
                        "workload_name": w.workload_name,
                        "aws_region": w.aws_region,
                    }
                    for w in workloads
                ]
        except Exception as e:
            st.warning(f"Could not load existing workloads: {e}")

        # Choice: Create new or update existing
        wat_action = st.radio(
            "Action",
            ["Create new WAT workload", "Update existing workload"],
            horizontal=True,
            key="wat_action",
        )

        if wat_action == "Create new WAT workload":
            # Workload name input
            wat_workload_name = st.text_input(
                "Workload Name",
                value=result.workload_name,
                key="wat_workload_name",
                help="Name for the workload in AWS Well-Architected Tool",
            )

            col1, col2 = st.columns(2)
            with col1:
                wat_region = st.selectbox(
                    "AWS Region",
                    [
                        "us-east-1", "us-east-2", "us-west-1", "us-west-2",
                        "eu-west-1", "eu-west-2", "eu-central-1",
                        "ap-southeast-1", "ap-southeast-2", "ap-northeast-1",
                    ],
                    key="wat_region",
                )
                wat_environment = st.selectbox(
                    "Environment",
                    ["PRODUCTION", "PREPRODUCTION"],
                    key="wat_environment",
                )
            with col2:
                review_owner = st.text_input(
                    "Review Owner (email)",
                    value=get_current_user_email() or "",
                    key="wat_review_owner",
                )
                wat_description = st.text_input(
                    "Workload Description",
                    value=f"Well-Architected Review for {wat_workload_name}",
                    key="wat_description",
                )

            if st.button("Create Workload & Push Answers", key="wat_create_btn"):
                # Check permissions first
                has_perms, perm_error = check_wat_permissions(wat_region)
                if not has_perms:
                    st.error(perm_error)
                else:
                    with st.spinner("Creating workload and pushing answers..."):
                        try:
                            wat_client = WATClient(region=wat_region)

                            # Create workload
                            workload_id, workload_arn = wat_client.create_workload(
                                name=wat_workload_name,
                                description=wat_description,
                                environment=wat_environment,
                                review_owner=review_owner,
                                aws_regions=[wat_region],
                            )

                            # Save to database
                            with get_db() as session:
                                wat_repo = WATRepository(session)
                                db_wat = wat_repo.create(
                                    user_id=get_current_user_id(),
                                    workload_id=workload_id,
                                    workload_arn=workload_arn,
                                    workload_name=wat_workload_name,
                                    aws_region=wat_region,
                                    analysis_id=st.session_state.get("current_analysis_id"),
                                )
                                session.commit()
                                st.session_state.wat_workload_id = db_wat.id

                            # Push answers
                            push_result = wat_client.push_answers(workload_id, result)

                            # Update push time
                            with get_db() as session:
                                wat_repo = WATRepository(session)
                                wat_repo.update_push_time(st.session_state.wat_workload_id)
                                session.commit()

                            st.session_state.wat_push_result = push_result
                            st.rerun()

                        except ValueError as e:
                            st.error(str(e))
                        except Exception as e:
                            st.error(f"Error creating workload: {e}")

        else:  # Update existing workload
            if not existing_workloads:
                st.info("No existing WAT workloads found. Create a new one first.")
            else:
                selected_wat = st.selectbox(
                    "Select workload to update",
                    existing_workloads,
                    format_func=lambda w: f"{w['workload_name']} ({w['aws_region']}) - {w['workload_id'][:8]}...",
                    key="wat_select_existing",
                )

                if st.button("Push Answers to Selected Workload", key="wat_update_btn"):
                    with st.spinner("Pushing answers to workload..."):
                        try:
                            wat_client = WATClient(region=selected_wat["aws_region"])

                            # Push answers
                            push_result = wat_client.push_answers(
                                selected_wat["workload_id"],
                                result,
                            )

                            # Update push time and link analysis
                            with get_db() as session:
                                wat_repo = WATRepository(session)
                                wat_repo.update_push_time(selected_wat["id"])
                                wat_repo.link_analysis(
                                    selected_wat["id"],
                                    st.session_state.get("current_analysis_id"),
                                )
                                session.commit()

                            st.session_state.wat_push_result = push_result
                            st.rerun()

                        except Exception as e:
                            st.error(f"Error pushing answers: {e}")

        # Show result after push
        if st.session_state.get("wat_push_result"):
            push_result = st.session_state.wat_push_result
            st.divider()

            if push_result.failure_count == 0:
                st.success(
                    f"Successfully pushed {push_result.success_count} answers! "
                    f"({push_result.skipped_count} skipped)"
                )
            else:
                st.warning(
                    f"Pushed {push_result.success_count} answers, "
                    f"{push_result.failure_count} failed, "
                    f"{push_result.skipped_count} skipped"
                )
                with st.expander("View failures"):
                    for q_id, error in push_result.failures:
                        st.error(f"**{q_id}:** {error}")

            if push_result.workload_url:
                st.link_button("Open in AWS Console", push_result.workload_url)

            # Clear the result after displaying
            if st.button("Dismiss", key="wat_dismiss_result"):
                del st.session_state.wat_push_result
                st.rerun()

# Navigation
st.divider()
col1, col2, col3 = st.columns(3)
with col1:
    st.page_link("pages/1_Upload.py", label="← Upload New Transcript", icon="📤")
with col2:
    st.page_link("pages/2_Analysis.py", label="← Back to Analysis", icon="🔍")
with col3:
    st.page_link("pages/4_History.py", label="View History →", icon="📚")
