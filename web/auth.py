"""
Authentication module for autowafr

Provides password hashing, login/logout, and session management.
Supports AWS ALB OIDC authentication for auto-login/registration.
"""

import os
import bcrypt
import jwt
import streamlit as st
from typing import Optional

from database import get_db
from models import User
from repository import UserRepository


def hash_password(password: str) -> str:
    """Hash a password using bcrypt"""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password against its hash"""
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def login(email: str, password: str) -> Optional[User]:
    """
    Attempt to log in a user.

    Returns User if successful, None if failed.
    """
    with get_db() as session:
        repo = UserRepository(session)
        user = repo.get_by_email(email)

        if user and user.is_active and verify_password(password, user.password_hash):
            # Store user info in session state
            st.session_state.user_id = user.id
            st.session_state.user_email = user.email
            st.session_state.user_name = user.full_name or user.email.split("@")[0]
            st.session_state.authenticated = True
            return user

        return None


def is_registration_enabled() -> bool:
    """Check if registration is enabled (requires REGISTRATION_CODE to be set)"""
    return bool(os.environ.get("REGISTRATION_CODE"))


def get_registration_code() -> Optional[str]:
    """Get the registration code from environment"""
    return os.environ.get("REGISTRATION_CODE")


def register(email: str, password: str, full_name: Optional[str] = None, registration_code: Optional[str] = None) -> tuple[Optional[User], Optional[str]]:
    """
    Register a new user.

    Returns (User, None) if successful, (None, error_message) if failed.
    """
    # Check if registration is enabled
    required_code = get_registration_code()
    if not required_code:
        return None, "Registration is disabled"

    # Validate registration code
    if registration_code != required_code:
        return None, "Invalid registration code"

    # Validate email format (basic check)
    if "@" not in email or "." not in email:
        return None, "Invalid email format"

    # Validate password strength
    if len(password) < 8:
        return None, "Password must be at least 8 characters"

    with get_db() as session:
        repo = UserRepository(session)

        # Check if email already exists
        existing = repo.get_by_email(email)
        if existing:
            return None, "Email already registered"

        # Create user
        password_hash = hash_password(password)
        user = repo.create(email, password_hash, full_name)
        session.commit()

        return user, None


def logout():
    """Log out the current user"""
    st.session_state.user_id = None
    st.session_state.user_email = None
    st.session_state.user_name = None
    st.session_state.authenticated = False

    # Clear other session state
    st.session_state.transcripts = []
    st.session_state.processed_transcript = None
    st.session_state.coverage_report = None
    st.session_state.analysis_result = None


def is_authenticated() -> bool:
    """Check if current session is authenticated"""
    return st.session_state.get("authenticated", False)


def is_oidc_enabled() -> bool:
    """Check if OIDC authentication is enabled"""
    return os.environ.get("OIDC_ENABLED", "").lower() in ("true", "1", "yes")


def oidc_auto_login(debug: bool = False) -> bool:
    """
    Check for AWS ALB OIDC headers and auto-login/register user.

    When a user passes through an ALB with OIDC configured, the ALB
    sets the x-amzn-oidc-data header containing a JWT with user claims.
    This function decodes the JWT and auto-logs in or registers the user.

    Args:
        debug: If True, display debug info about received headers

    Returns True if user was authenticated via OIDC.
    """
    # Skip if already authenticated
    if is_authenticated():
        return True

    # Get all headers for debugging/lookup
    headers = st.context.headers

    if debug:
        st.sidebar.markdown("**OIDC Debug Info:**")
        st.sidebar.code(dict(headers))

    # Check for ALB OIDC header (try multiple variations)
    oidc_data = (
        headers.get("x-amzn-oidc-data")
        or headers.get("X-Amzn-Oidc-Data")
        or headers.get("X-AMZN-OIDC-DATA")
    )
    if not oidc_data:
        if debug:
            st.sidebar.warning("No OIDC header found")
        return False

    # Decode JWT (ALB already verified it, so we skip signature verification)
    try:
        payload = jwt.decode(oidc_data, options={"verify_signature": False})
        email = payload.get("email")
        name = payload.get("name") or payload.get("given_name")
    except jwt.exceptions.DecodeError:
        return False
    except Exception:
        return False

    if not email:
        return False

    # Try to find existing user or create new one
    with get_db() as session:
        repo = UserRepository(session)
        user = repo.get_by_email(email)

        if not user:
            # Auto-register new user (no password needed for OIDC)
            user = repo.create(
                email=email,
                password_hash="OIDC_USER",  # Placeholder, can't login with password
                full_name=name
            )
            session.commit()

        # Check if user is active
        if not user.is_active:
            return False

        # Set session state
        st.session_state.user_id = user.id
        st.session_state.user_email = user.email
        st.session_state.user_name = user.full_name or email.split("@")[0]
        st.session_state.authenticated = True

    return True


def get_current_user_id() -> Optional[int]:
    """Get the current user's ID"""
    if is_authenticated():
        return st.session_state.get("user_id")
    return None


def get_current_user_email() -> Optional[str]:
    """Get the current user's email"""
    if is_authenticated():
        return st.session_state.get("user_email")
    return None


def get_current_user_name() -> Optional[str]:
    """Get the current user's display name"""
    if is_authenticated():
        return st.session_state.get("user_name")
    return None


def require_auth():
    """
    Require authentication for a page.

    Call at the top of any page that requires login.
    Redirects to login page if not authenticated.
    """
    if not is_authenticated():
        st.warning("Please log in to access this page.")
        st.page_link("pages/0_Login.py", label="Go to Login", icon="🔐")
        st.stop()


def render_user_info():
    """Render user info and logout button in sidebar"""
    if is_authenticated():
        st.sidebar.divider()
        st.sidebar.markdown(f"**Logged in as:** {get_current_user_name()}")
        st.sidebar.caption(get_current_user_email())

        if st.sidebar.button("Logout", key="logout_btn"):
            logout()
            st.rerun()
