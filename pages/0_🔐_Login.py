"""
VibeBites Login Page
Handles user authentication and login.
"""
import streamlit as st
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from utils.auth import AuthManager
from utils.styling import inject_custom_css

# Page configuration
st.set_page_config(
    page_title="Login - VibeBites",
    page_icon="🔐",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# Apply custom styling
inject_custom_css()

# Initialize auth state
AuthManager.initialize_auth_state()


def show_login_form():
    """Display the login form."""

    # Header
    st.markdown("""
        <div style="text-align: center; margin-bottom: 2rem;">
            <h1 style="color: #6B4423; font-size: 2.5rem; margin-bottom: 0.5rem;">
                ☕ VibeBites
            </h1>
            <p style="color: #8B6F47; font-size: 1.1rem;">
                Brewing insights from your Slack conversations
            </p>
        </div>
    """, unsafe_allow_html=True)

    st.divider()

    # Login card
    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        st.markdown("""
            <div style="
                background-color: #F5F0EA;
                border: 1px solid #DCBCA0;
                border-radius: 12px;
                padding: 2rem;
                box-shadow: 0 4px 12px rgba(107, 68, 35, 0.1);
            ">
                <h3 style="color: #6B4423; text-align: center; margin-bottom: 1.5rem; border-bottom: none;">
                    🔐 Sign In
                </h3>
            </div>
        """, unsafe_allow_html=True)

        # Login form
        with st.form("login_form", clear_on_submit=False):
            username = st.text_input(
                "Username",
                placeholder="Enter your username",
                key="login_username"
            )

            password = st.text_input(
                "Password",
                type="password",
                placeholder="Enter your password",
                key="login_password"
            )

            col_btn1, col_btn2 = st.columns(2)

            with col_btn1:
                submit_button = st.form_submit_button(
                    "🔓 Login",
                    type="primary",
                    use_container_width=True
                )

            with col_btn2:
                clear_button = st.form_submit_button(
                    "Clear",
                    use_container_width=True
                )

        # Handle form submission
        if submit_button:
            if not username or not password:
                st.error("⚠️ Please enter both username and password.")
            else:
                with st.spinner("Authenticating..."):
                    if AuthManager.login(username, password):
                        st.success(f"✅ Welcome back, {st.session_state.user_info['name']}!")
                        st.balloons()

                        # Show redirect message
                        st.info("Redirecting to dashboard...")

                        # Use a button to redirect
                        if st.button("📊 Go to Dashboard", type="primary", use_container_width=True):
                            st.switch_page("app.py")

                        # Auto-redirect after a moment
                        st.markdown("""
                            <meta http-equiv="refresh" content="2;url=/" />
                        """, unsafe_allow_html=True)
                    else:
                        st.error("❌ Invalid username or password. Please try again.")

        # Demo credentials info
        st.divider()

        with st.expander("ℹ️ Demo Credentials"):
            st.markdown("""
                **Demo Accounts:**

                **Admin Account:**
                - Username: `admin`
                - Password: `admin123`

                **Demo Account:**
                - Username: `demo`
                - Password: `demo123`

                ---

                *Note: This is a demo authentication system. In production, use proper
                password hashing, secure storage, and OAuth integration.*
            """)


def show_already_logged_in():
    """Display message for already logged-in users."""
    st.success(f"✅ You are already logged in as **{st.session_state.user_info['name']}**")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("📊 Go to Dashboard", type="primary", use_container_width=True):
            st.switch_page("app.py")

    with col2:
        if st.button("🚪 Logout", use_container_width=True):
            AuthManager.logout()
            st.rerun()


def main():
    """Main login page flow."""

    # Check if user is already authenticated
    if AuthManager.is_authenticated():
        # Header
        st.title("☕ VibeBites")
        st.caption("You're already signed in")
        st.divider()

        show_already_logged_in()
    else:
        # Show login form
        show_login_form()

    # Footer
    st.markdown("""
        <div style="text-align: center; margin-top: 3rem; padding-top: 2rem; border-top: 1px solid #E8D5C4;">
            <p style="color: #8B6F47; font-size: 0.9rem;">
                🎵 VibeBites - Slack Summary Dashboard
            </p>
            <p style="color: #C99559; font-size: 0.85rem;">
                Need help? Contact your administrator
            </p>
        </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
