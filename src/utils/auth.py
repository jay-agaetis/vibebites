"""
Authentication utilities for VibeBites.
Handles user login, logout, and session management.
"""

import streamlit as st
import hashlib
from typing import Optional, Dict, Any


class AuthManager:
    """Manages user authentication and session state."""

    # Demo users (in production, this would be a database)
    USERS_DB = {
        'admin': {
            'password_hash': hashlib.sha256('admin123'.encode()).hexdigest(),
            'name': 'Admin User',
            'email': 'admin@vibebites.com'
        },
        'demo': {
            'password_hash': hashlib.sha256('demo123'.encode()).hexdigest(),
            'name': 'Demo User',
            'email': 'demo@vibebites.com'
        }
    }

    @staticmethod
    def initialize_auth_state():
        """Initialize authentication session state variables."""
        if 'authenticated' not in st.session_state:
            st.session_state.authenticated = False
        if 'username' not in st.session_state:
            st.session_state.username = None
        if 'user_info' not in st.session_state:
            st.session_state.user_info = None

    @staticmethod
    def hash_password(password: str) -> str:
        """
        Hash a password using SHA256.

        Args:
            password: Plain text password

        Returns:
            Hashed password
        """
        return hashlib.sha256(password.encode()).hexdigest()

    @staticmethod
    def verify_credentials(username: str, password: str) -> tuple[bool, Optional[Dict[str, Any]]]:
        """
        Verify user credentials.

        Args:
            username: Username to verify
            password: Password to verify

        Returns:
            Tuple of (is_valid, user_info)
        """
        if username not in AuthManager.USERS_DB:
            return False, None

        user = AuthManager.USERS_DB[username]
        password_hash = AuthManager.hash_password(password)

        if password_hash == user['password_hash']:
            user_info = {
                'username': username,
                'name': user['name'],
                'email': user['email']
            }
            return True, user_info

        return False, None

    @staticmethod
    def login(username: str, password: str) -> bool:
        """
        Attempt to log in a user.

        Args:
            username: Username
            password: Password

        Returns:
            True if login successful, False otherwise
        """
        is_valid, user_info = AuthManager.verify_credentials(username, password)

        if is_valid:
            st.session_state.authenticated = True
            st.session_state.username = username
            st.session_state.user_info = user_info
            return True

        return False

    @staticmethod
    def logout():
        """Log out the current user."""
        st.session_state.authenticated = False
        st.session_state.username = None
        st.session_state.user_info = None

    @staticmethod
    def is_authenticated() -> bool:
        """
        Check if user is authenticated.

        Returns:
            True if authenticated, False otherwise
        """
        return st.session_state.get('authenticated', False)

    @staticmethod
    def get_current_user() -> Optional[Dict[str, Any]]:
        """
        Get current user information.

        Returns:
            User info dict or None if not authenticated
        """
        return st.session_state.get('user_info', None)

    @staticmethod
    def require_auth():
        """
        Require authentication to access a page.
        Redirects to login page if not authenticated.
        """
        AuthManager.initialize_auth_state()

        if not AuthManager.is_authenticated():
            st.warning("⚠️ Please log in to access this page.")
            if st.button("🔐 Go to Login", type="primary", use_container_width=True):
                st.switch_page("pages/0_🔐_Login.py")
            st.stop()

    @staticmethod
    def add_user(username: str, password: str, name: str, email: str) -> bool:
        """
        Add a new user (for future use).

        Args:
            username: Username
            password: Password
            name: Full name
            email: Email address

        Returns:
            True if user added successfully, False if username exists
        """
        if username in AuthManager.USERS_DB:
            return False

        AuthManager.USERS_DB[username] = {
            'password_hash': AuthManager.hash_password(password),
            'name': name,
            'email': email
        }
        return True
