"""Browser-facing HTML routes for Phase 1 foundation."""

from __future__ import annotations

from zoneinfo import available_timezones

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from pydantic import ValidationError

from app.schemas.auth import (
    LoginInput,
    PasswordChangeInput,
    ProfileUpdateInput,
    RegisterInput,
    format_pydantic_errors,
)
from app.security.decorators import (
    anonymous_only,
    is_safe_redirect_url,
    load_current_user,
    login_required,
)
from app.security.rate_limit import login_rate_limiter
from app.services.auth_service import (
    DuplicateEmailError,
    InvalidCredentialsError,
    authenticate_user,
    change_user_password,
    register_user,
    update_user_profile,
)

web_bp = Blueprint("web", __name__)

_COMMON_TIMEZONES = sorted(
    {
        "UTC",
        "America/New_York",
        "America/Chicago",
        "America/Denver",
        "America/Los_Angeles",
        "Europe/London",
        "Europe/Berlin",
        "Asia/Kolkata",
        "Asia/Singapore",
        "Asia/Tokyo",
        "Australia/Sydney",
    }
    | (available_timezones() & {"UTC"})
)


def _client_rate_limit_key(email: str) -> str:
    ip_addr = request.remote_addr or "unknown"
    return f"login:{ip_addr}:{email.strip().lower()}"


@web_bp.get("/")
def index():
    """Public Agent Trio homepage."""
    return render_template("home/index.html")


@web_bp.get("/terms")
def terms():
    """Terms and Conditions page."""
    return render_template("pages/terms.html")


@web_bp.get("/privacy")
def privacy():
    """Privacy Policy page."""
    return render_template("pages/privacy.html")


@web_bp.get("/cookies")
def cookies():
    """Cookie Policy page."""
    return render_template("pages/cookies.html")


@web_bp.get("/security")
def security_page():
    """Security and Trust overview page."""
    return render_template("pages/security.html")


@web_bp.get("/faq")
def faq():
    """Help Center and Frequently Asked Questions page."""
    return render_template("pages/faq.html")


@web_bp.get("/roadmap")
def roadmap():
    """Customer-facing Product Roadmap page."""
    return render_template("pages/roadmap.html")


@web_bp.route("/register", methods=["GET", "POST"])
@anonymous_only
def register():
    """User registration screen and form handler."""
    form_errors: dict[str, str] = {}
    form_data = {
        "full_name": "",
        "email": "",
        "timezone": "UTC",
    }

    if request.method == "POST":
        form_data = {
            "full_name": request.form.get("full_name", "").strip(),
            "email": request.form.get("email", "").strip(),
            "timezone": request.form.get("timezone", "UTC").strip() or "UTC",
        }
        try:
            payload = RegisterInput(
                full_name=form_data["full_name"],
                email=form_data["email"],
                password=request.form.get("password", ""),
                confirm_password=request.form.get("confirm_password", ""),
                timezone=form_data["timezone"],
            )
            user = register_user(payload)
            session.clear()
            session["user_id"] = str(user.id)
            session.permanent = True
            current_app.logger.info("New user account registered id=%s", user.id)
            flash("Welcome to Agent Trio! Your account is ready.", "success")
            return redirect(url_for("web.dashboard"))
        except ValidationError as exc:
            form_errors = format_pydantic_errors(exc)
        except DuplicateEmailError as exc:
            form_errors["email"] = str(exc)

    return render_template(
        "auth/register.html",
        form_errors=form_errors,
        form_data=form_data,
        timezones=_COMMON_TIMEZONES,
    )


@web_bp.route("/login", methods=["GET", "POST"])
@anonymous_only
def login():
    """User login screen and form handler with rate limiting."""
    form_errors: dict[str, str] = {}
    email_value = ""
    next_url = request.args.get("next") or request.form.get("next")

    if request.method == "POST":
        email_value = request.form.get("email", "").strip()
        rate_key = _client_rate_limit_key(email_value)
        max_attempts = current_app.config["LOGIN_RATE_LIMIT_MAX_ATTEMPTS"]
        window_seconds = current_app.config["LOGIN_RATE_LIMIT_WINDOW_SECONDS"]

        limited, retry_after = login_rate_limiter.is_limited(
            rate_key,
            max_attempts=max_attempts,
            window_seconds=window_seconds,
        )
        if limited:
            flash(
                f"Too many failed login attempts. Please wait {retry_after} seconds and try again.",
                "error",
            )
            return (
                render_template(
                    "auth/login.html",
                    form_errors=form_errors,
                    email_value=email_value,
                    next_url=next_url,
                ),
                429,
            )

        try:
            payload = LoginInput(
                email=email_value,
                password=request.form.get("password", ""),
            )
            user = authenticate_user(payload)
            login_rate_limiter.clear(rate_key)
            session.clear()
            session["user_id"] = str(user.id)
            session.permanent = True
            current_app.logger.info("User signed in id=%s", user.id)
            flash("Signed in successfully.", "success")
            if is_safe_redirect_url(next_url):
                return redirect(next_url)
            return redirect(url_for("web.dashboard"))
        except ValidationError as exc:
            form_errors = format_pydantic_errors(exc)
        except InvalidCredentialsError as exc:
            login_rate_limiter.record_failure(rate_key, window_seconds=window_seconds)
            flash(str(exc), "error")
            return (
                render_template(
                    "auth/login.html",
                    form_errors=form_errors,
                    email_value=email_value,
                    next_url=next_url,
                ),
                401,
            )

    return render_template(
        "auth/login.html",
        form_errors=form_errors,
        email_value=email_value,
        next_url=next_url,
    )


@web_bp.post("/logout")
def logout():
    """Terminate current user session."""
    user = load_current_user()
    if user is not None:
        current_app.logger.info("User signed out id=%s", user.id)
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("web.login"))


@web_bp.get("/dashboard")
@login_required
def dashboard():
    """Authenticated Phase 1 dashboard placeholder."""
    user = load_current_user()
    return render_template("dashboard/index.html", user=user)


@web_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    """Authenticated profile and settings screen."""
    user = load_current_user()
    profile_errors: dict[str, str] = {}
    password_errors: dict[str, str] = {}

    if request.method == "POST":
        action = request.form.get("action", "")
        if action == "update_profile":
            try:
                payload = ProfileUpdateInput(
                    full_name=request.form.get("full_name", "").strip(),
                    timezone=request.form.get("timezone", "UTC").strip(),
                )
                update_user_profile(user, payload)
                flash("Profile settings updated.", "success")
                return redirect(url_for("web.profile"))
            except ValidationError as exc:
                profile_errors = format_pydantic_errors(exc)
        elif action == "change_password":
            try:
                payload = PasswordChangeInput(
                    current_password=request.form.get("current_password", ""),
                    new_password=request.form.get("new_password", ""),
                    confirm_new_password=request.form.get("confirm_new_password", ""),
                )
                change_user_password(user, payload)
                flash("Password updated successfully.", "success")
                return redirect(url_for("web.profile"))
            except ValidationError as exc:
                password_errors = format_pydantic_errors(exc)
            except InvalidCredentialsError as exc:
                password_errors["current_password"] = str(exc)

    return render_template(
        "profile/settings.html",
        user=user,
        profile_errors=profile_errors,
        password_errors=password_errors,
        timezones=_COMMON_TIMEZONES,
    )
