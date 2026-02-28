"""Authentication form components — Login, Register (multi-step), Password Reset."""

import streamlit as st
from api.auth import login, request_otp, register, request_reset_otp, reset_password
from utils.validators import validate_email, validate_password, validate_otp
from utils.session import set_authenticated, reset_registration_flow


def render_login_page():
    """Render the login page with email/password form."""
    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        st.markdown("# 🤖 RAG Chat")
        st.markdown("### Login to Your Account")

        with st.form("login_form", clear_on_submit=False):
            email = st.text_input("Email", placeholder="you@example.com")
            password = st.text_input("Password", type="password", placeholder="••••••••")
            submitted = st.form_submit_button("Login", use_container_width=True)

        if submitted:
            email_valid, email_error = validate_email(email)
            if not email_valid:
                st.error(email_error)
            elif not password:
                st.error("Password is required")
            else:
                with st.spinner("Logging in..."):
                    result = login(email, password)
                if result["success"]:
                    set_authenticated(email, result["data"]["access_token"])
                    st.rerun()
                else:
                    st.error(result["error"] or "Login failed")

        st.markdown("---")

        col_reg, col_reset = st.columns(2)
        with col_reg:
            if st.button("Create an Account", use_container_width=True, type="primary"):
                st.session_state.current_page = "register"
                reset_registration_flow()
                st.rerun()
        with col_reset:
            if st.button("Forgot Password?", use_container_width=True):
                st.session_state.current_page = "reset_password"
                st.rerun()


def render_register_page():
    """Render the multi-step registration page (OTP → password)."""
    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        st.markdown("# 🤖 RAG Chat")
        st.markdown("### Create Your Account")

        # ── Step 1: Request OTP ───────────────────────────────────────
        if not st.session_state.otp_sent:
            st.subheader("Step 1 · Enter Your Email")

            with st.form("request_otp_form"):
                email = st.text_input(
                    "Email",
                    value=st.session_state.register_email or "",
                    placeholder="you@example.com",
                )
                submitted = st.form_submit_button("Send OTP", use_container_width=True)

            if submitted:
                email_valid, email_error = validate_email(email)
                if not email_valid:
                    st.error(email_error)
                else:
                    with st.spinner("Sending OTP..."):
                        result = request_otp(email)
                    if result["success"]:
                        st.session_state.register_email = email
                        st.session_state.otp_sent = True
                        st.success("Check your email for the OTP (valid for 10 minutes)")
                        st.rerun()
                    else:
                        st.error(result["error"] or "Failed to send OTP")

        # ── Step 2: Verify OTP + create password ─────────────────────
        else:
            st.subheader("Step 2 · Verify & Create Password")
            st.info(f"OTP sent to **{st.session_state.register_email}**")

            with st.form("register_form"):
                otp = st.text_input("OTP (6 digits)", placeholder="123456", max_chars=6)
                password = st.text_input(
                    "Password", type="password", placeholder="••••••••",
                    help="At least 8 characters",
                )
                confirm = st.text_input(
                    "Confirm Password", type="password", placeholder="••••••••",
                )
                submitted = st.form_submit_button("Register", use_container_width=True)

            if submitted:
                otp_valid, otp_error = validate_otp(otp)
                if not otp_valid:
                    st.error(otp_error)
                elif password != confirm:
                    st.error("Passwords do not match")
                else:
                    pw_valid, pw_error = validate_password(password)
                    if not pw_valid:
                        st.error(pw_error)
                    else:
                        with st.spinner("Creating account..."):
                            result = register(
                                st.session_state.register_email, otp, password,
                            )
                        if result["success"]:
                            st.success("Registration successful! Redirecting to login…")
                            reset_registration_flow()
                            st.session_state.current_page = "login"
                            st.rerun()
                        else:
                            st.error(result["error"] or "Registration failed")

            if st.button("← Back to Email", use_container_width=True):
                reset_registration_flow()
                st.rerun()

        st.markdown("---")
        if st.button("Already have an account? Login", use_container_width=True):
            st.session_state.current_page = "login"
            reset_registration_flow()
            st.rerun()


def render_password_reset_page():
    """Render the multi-step password reset page (OTP → new password)."""
    # Local state for the reset flow
    if "reset_otp_sent" not in st.session_state:
        st.session_state.reset_otp_sent = False
    if "reset_email" not in st.session_state:
        st.session_state.reset_email = None

    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:
        st.markdown("# 🤖 RAG Chat")
        st.markdown("### Reset Your Password")

        # ── Step 1: Request reset OTP ─────────────────────────────────
        if not st.session_state.reset_otp_sent:
            st.subheader("Step 1 · Enter Your Email")

            with st.form("request_reset_otp_form"):
                email = st.text_input(
                    "Email",
                    value=st.session_state.reset_email or "",
                    placeholder="you@example.com",
                )
                submitted = st.form_submit_button("Send Reset OTP", use_container_width=True)

            if submitted:
                email_valid, email_error = validate_email(email)
                if not email_valid:
                    st.error(email_error)
                else:
                    with st.spinner("Sending reset OTP..."):
                        result = request_reset_otp(email)
                    if result["success"]:
                        st.session_state.reset_email = email
                        st.session_state.reset_otp_sent = True
                        st.success("Check your email for the OTP (valid for 10 minutes)")
                        st.rerun()
                    else:
                        st.error(result["error"] or "Failed to send reset OTP")

        # ── Step 2: Enter OTP + new password ──────────────────────────
        else:
            st.subheader("Step 2 · Verify & Set New Password")
            st.info(f"OTP sent to **{st.session_state.reset_email}**")

            with st.form("reset_password_form"):
                otp = st.text_input("OTP (6 digits)", placeholder="123456", max_chars=6)
                new_password = st.text_input(
                    "New Password", type="password", placeholder="••••••••",
                    help="At least 8 characters",
                )
                confirm = st.text_input(
                    "Confirm Password", type="password", placeholder="••••••••",
                )
                submitted = st.form_submit_button("Reset Password", use_container_width=True)

            if submitted:
                otp_valid, otp_error = validate_otp(otp)
                if not otp_valid:
                    st.error(otp_error)
                elif new_password != confirm:
                    st.error("Passwords do not match")
                else:
                    pw_valid, pw_error = validate_password(new_password)
                    if not pw_valid:
                        st.error(pw_error)
                    else:
                        with st.spinner("Resetting password..."):
                            result = reset_password(
                                st.session_state.reset_email, otp, new_password,
                            )
                        if result["success"]:
                            st.success("Password reset successful! Redirecting to login…")
                            st.session_state.reset_otp_sent = False
                            st.session_state.reset_email = None
                            st.session_state.current_page = "login"
                            st.rerun()
                        else:
                            st.error(result["error"] or "Password reset failed")

            if st.button("← Back to Email", use_container_width=True):
                st.session_state.reset_otp_sent = False
                st.session_state.reset_email = None
                st.rerun()

        st.markdown("---")
        if st.button("Back to Login", use_container_width=True):
            st.session_state.current_page = "login"
            st.session_state.reset_otp_sent = False
            st.session_state.reset_email = None
            st.rerun()

