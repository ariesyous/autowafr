"""
Progress tracking helpers for Streamlit UI
"""

import streamlit as st
from typing import Optional


class ProgressTracker:
    """Helper class to track and display progress in Streamlit"""

    def __init__(self, total: int, description: str = "Processing"):
        self.total = total
        self.current = 0
        self.description = description
        self.progress_bar = st.progress(0)
        self.status_text = st.empty()

    def update(self, current: int, total: int, message: str):
        """Update progress bar and status message"""
        self.current = current
        self.total = total
        progress = current / total if total > 0 else 0
        self.progress_bar.progress(progress)
        self.status_text.text(f"[{current}/{total}] {message}")

    def complete(self, message: str = "Complete"):
        """Mark progress as complete"""
        self.progress_bar.progress(1.0)
        self.status_text.text(f"✅ {message}")

    def error(self, message: str):
        """Display error state"""
        self.status_text.error(f"❌ {message}")


def create_progress_callback(progress_bar, status_text):
    """
    Create a progress callback function for use with WARAutomation.run_analysis()

    Args:
        progress_bar: Streamlit progress bar element
        status_text: Streamlit text element for status messages

    Returns:
        Callback function(current, total, message)
    """
    def callback(current: int, total: int, message: str):
        progress = current / total if total > 0 else 0
        progress_bar.progress(progress)
        status_text.text(f"[{current + 1}/{total}] {message}")

    return callback
