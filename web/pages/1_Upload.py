"""
Upload Page - File upload and configuration
"""

import streamlit as st
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from transcript_processor import TranscriptProcessor, ProcessedTranscript

# Import sidebar component
sys.path.insert(0, str(Path(__file__).parent.parent))
from components.sidebar import render_provider_settings
from auth import require_auth, render_user_info, get_current_user_id
from database import get_db
from repository import TranscriptRepository

st.set_page_config(
    page_title="Upload - autowafr",
    page_icon="📤",
    layout="wide",
)

# Auth check
render_user_info()
require_auth()

st.title("📤 Upload Transcripts")

# Render provider settings in sidebar
render_provider_settings()

st.markdown("""
Upload your meeting transcript files (.txt) to analyze for Well-Architected Framework coverage.
You can upload multiple files (1-4) which will be automatically merged.
""")

# Show previous uploads from database
st.divider()
st.subheader("Previous Uploads")

user_id = get_current_user_id()
previous_transcripts = []

try:
    with get_db() as session:
        repo = TranscriptRepository(session)
        transcripts_db = repo.get_by_user(user_id, limit=5)
        # Convert to dicts while session is open
        for t in transcripts_db:
            previous_transcripts.append({
                "id": t.id,
                "source_file": t.source_file,
                "word_count": t.word_count,
                "created_at": t.created_at,
            })
except Exception:
    pass  # DB not available

if previous_transcripts:
    for t in previous_transcripts:
        col1, col2, col3 = st.columns([3, 1, 1])
        with col1:
            st.caption(f"**{t['source_file']}** - {t['word_count']:,} words")
        with col2:
            st.caption(t["created_at"].strftime("%Y-%m-%d %H:%M") if t["created_at"] else "")
        with col3:
            if st.button("Load", key=f"load_{t['id']}"):
                # Load transcript from DB in a new session
                try:
                    with get_db() as session:
                        repo = TranscriptRepository(session)
                        db_transcript = repo.get_by_id(t["id"])
                        if db_transcript:
                            st.session_state.processed_transcript = db_transcript.to_dataclass()
                            st.session_state.current_transcript_id = t["id"]
                            st.session_state.coverage_report = None
                            st.session_state.analysis_result = None
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed to load transcript: {e}")
else:
    st.caption("No previous uploads")

st.divider()

# Workload name input
st.session_state.workload_name = st.text_input(
    "Workload Name",
    value=st.session_state.get("workload_name", "Workload"),
    help="Name of the workload being reviewed (appears in reports)",
)

# File upload
uploaded_files = st.file_uploader(
    "Upload Transcript Files",
    type=["txt"],
    accept_multiple_files=True,
    help="Upload 1-4 transcript files in .txt format",
)

if uploaded_files:
    if len(uploaded_files) > 4:
        st.warning("Maximum 4 files allowed. Only the first 4 will be processed.")
        uploaded_files = uploaded_files[:4]

    st.divider()
    st.subheader("Uploaded Files Preview")

    processor = TranscriptProcessor()
    transcripts = []

    for i, file in enumerate(uploaded_files):
        with st.expander(f"📄 {file.name}", expanded=(i == 0)):
            # Read file content
            content = file.read().decode("utf-8", errors="ignore")
            file.seek(0)  # Reset for potential re-read

            # Process content
            try:
                transcript = processor.process_content(content, file.name)
                transcripts.append(transcript)

                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Words", f"{transcript.word_count:,}")
                with col2:
                    st.metric("Format", transcript.source_type.title())
                with col3:
                    st.metric("Speakers", len(transcript.speakers) or "Unknown")

                if transcript.speakers:
                    st.caption(f"Speakers: {', '.join(transcript.speakers)}")

                # Show preview
                preview_lines = content[:1000]
                if len(content) > 1000:
                    preview_lines += "\n..."
                st.text_area(
                    "Content Preview",
                    preview_lines,
                    height=150,
                    disabled=True,
                    key=f"preview_{i}",
                )

            except Exception as e:
                st.error(f"Error processing file: {e}")

    # Merge transcripts if multiple
    if transcripts:
        st.divider()

        if len(transcripts) > 1:
            st.info(f"📎 {len(transcripts)} files will be merged for analysis")
            merged = processor.merge_transcripts(transcripts)
        else:
            merged = transcripts[0]

        # Show merged stats
        st.subheader("Combined Transcript Summary")
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Words", f"{merged.word_count:,}")
        with col2:
            st.metric("Files", len(transcripts))
        with col3:
            st.metric("Speakers", len(merged.speakers) or "Unknown")
        with col4:
            st.metric("Segments", len(merged.segments))

        # Save to database option
        save_to_db = st.checkbox("Save transcript to database", value=True,
                                  help="Save this transcript for future use")

        if st.button("Process Transcript", type="primary"):
            # Store in session state
            st.session_state.processed_transcript = merged
            st.session_state.transcripts = transcripts

            # Clear downstream state when new transcript is uploaded
            st.session_state.coverage_report = None
            st.session_state.analysis_result = None

            # Save to database if requested
            if save_to_db:
                try:
                    with get_db() as session:
                        repo = TranscriptRepository(session)
                        db_transcript = repo.create(merged, user_id)
                        st.session_state.current_transcript_id = db_transcript.id
                        session.commit()
                    st.success("Transcript saved to database!")
                except Exception as e:
                    st.warning(f"Could not save to database: {e}")

            st.success("Transcript ready for analysis!")

            # Navigation
            st.page_link("pages/2_Analysis.py", label="Proceed to Analysis →", icon="🔍")

else:
    # No files uploaded - show current state
    if st.session_state.get("processed_transcript"):
        st.info(f"Currently loaded: {st.session_state.processed_transcript.source_file} "
                f"({st.session_state.processed_transcript.word_count:,} words)")

        col1, col2 = st.columns(2)
        with col1:
            if st.button("Clear Current Transcript"):
                st.session_state.processed_transcript = None
                st.session_state.transcripts = []
                st.session_state.coverage_report = None
                st.session_state.analysis_result = None
                st.session_state.current_transcript_id = None
                st.rerun()
        with col2:
            st.page_link("pages/2_Analysis.py", label="Continue to Analysis →", icon="🔍")
