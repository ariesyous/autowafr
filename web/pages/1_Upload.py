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

st.set_page_config(
    page_title="Upload - autowafr",
    page_icon="📤",
    layout="wide",
)

st.title("📤 Upload Transcripts")

# Render provider settings in sidebar
render_provider_settings()

st.markdown("""
Upload your meeting transcript files (.txt) to analyze for Well-Architected Framework coverage.
You can upload multiple files (1-4) which will be automatically merged.
""")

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

        # Store in session state
        st.session_state.processed_transcript = merged
        st.session_state.transcripts = transcripts

        # Clear downstream state when new transcript is uploaded
        if "coverage_report" in st.session_state:
            st.session_state.coverage_report = None
        if "analysis_result" in st.session_state:
            st.session_state.analysis_result = None

        st.success("✅ Transcript ready for analysis!")

        # Navigation
        st.divider()
        col1, col2 = st.columns([1, 4])
        with col1:
            st.page_link("pages/2_Analysis.py", label="Proceed to Analysis →", icon="🔍")

else:
    # No files uploaded - show current state
    if st.session_state.get("processed_transcript"):
        st.info(f"Currently loaded: {st.session_state.processed_transcript.source_file} "
                f"({st.session_state.processed_transcript.word_count:,} words)")

        if st.button("Clear Current Transcript"):
            st.session_state.processed_transcript = None
            st.session_state.transcripts = []
            st.session_state.coverage_report = None
            st.session_state.analysis_result = None
            st.rerun()
