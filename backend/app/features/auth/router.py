from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.security import create_access_token, create_csrf_token
from app.db.session import get_db
from app.features.auth.cookies import clear_auth_cookies, set_auth_cookies
from app.features.auth.csrf import require_csrf_for_unsafe_methods
from app.features.auth.dependencies import get_current_user
from app.features.auth.rate_limit import (
    enforce_login_rate_limit,
    enforce_signup_rate_limit,
)
from app.features.auth.schemas import AuthResponse, EmailRequest, MessageResponse
from app.features.auth.schemas import PasswordChange, PasswordResetConfirm
from app.features.auth.schemas import PasswordResetRequest, UserCreate, UserLogin
from app.features.auth.schemas import UserRead, VerifyEmailRequest
from app.features.auth.service import (
    EmailAlreadyRegisteredError,
    EmailNotVerifiedError,
    InvalidAuthTokenError,
    InvalidCurrentPasswordError,
    authenticate_user,
    change_password,
    request_password_reset,
    resend_email_verification,
    reset_password,
    signup_user,
    verify_email,
)
from app.models.user import User


router = APIRouter(tags=["auth"])
protected_router = APIRouter(
    dependencies=[
        Depends(get_current_user),
        Depends(require_csrf_for_unsafe_methods),
    ],
)


@router.post("/signup", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def signup(
    payload: UserCreate,
    request: Request,
    db: Session = Depends(get_db),
):
    enforce_signup_rate_limit(request, payload.email)
    try:
        return signup_user(db, payload)
    except EmailAlreadyRegisteredError as exc:
        raise AppError(
            code="auth.email_registered",
            message="Email is already registered.",
            status_code=status.HTTP_409_CONFLICT,
        ) from exc


@router.post("/login", response_model=AuthResponse)
def login(
    payload: UserLogin,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    enforce_login_rate_limit(request, payload.email)
    try:
        user = authenticate_user(db, payload.email, payload.password)
    except EmailNotVerifiedError as exc:
        raise AppError(
            code="auth.email_verification_required",
            message="Email verification required.",
            status_code=status.HTTP_403_FORBIDDEN,
        ) from exc

    if user is None:
        raise AppError(
            code="auth.invalid_credentials",
            message="Invalid email or password",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    access_token = create_access_token(
        subject=str(user.id),
        token_version=user.token_version,
    )
    csrf_token = create_csrf_token()
    set_auth_cookies(
        response,
        access_token=access_token,
        csrf_token=csrf_token,
    )
    return AuthResponse(user=user)


@router.post("/verify-email", response_model=MessageResponse)
def verify_email_address(
    payload: VerifyEmailRequest,
    db: Session = Depends(get_db),
):
    try:
        verify_email(db, payload.token)
    except InvalidAuthTokenError as exc:
        raise AppError(
            code="auth.invalid_or_expired_token",
            message="Invalid or expired verification token.",
            status_code=status.HTTP_400_BAD_REQUEST,
        ) from exc

    return MessageResponse(message="Email verified.")


@router.post(
    "/resend-verification",
    response_model=MessageResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def resend_verification_email(
    payload: EmailRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    enforce_signup_rate_limit(request, payload.email)
    resend_email_verification(db, payload.email)
    return MessageResponse(
        message="If the account needs verification, an email has been sent."
    )


@router.post(
    "/password-reset/request",
    response_model=MessageResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def request_password_reset_email(
    payload: PasswordResetRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    enforce_login_rate_limit(request, payload.email)
    request_password_reset(db, payload.email)
    return MessageResponse(
        message="If the account exists, a password reset email has been sent."
    )


@router.post("/password-reset/confirm", response_model=MessageResponse)
def confirm_password_reset(
    payload: PasswordResetConfirm,
    response: Response,
    db: Session = Depends(get_db),
):
    try:
        reset_password(db, payload.token, payload.password)
    except InvalidAuthTokenError as exc:
        raise AppError(
            code="auth.invalid_or_expired_token",
            message="Invalid or expired password reset token.",
            status_code=status.HTTP_400_BAD_REQUEST,
        ) from exc

    clear_auth_cookies(response)
    return MessageResponse(message="Password has been reset.")


@protected_router.get("/me", response_model=UserRead)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@protected_router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
):
    clear_auth_cookies(response)


@protected_router.post("/password", status_code=status.HTTP_204_NO_CONTENT)
def update_password(
    payload: PasswordChange,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        change_password(
            db,
            current_user,
            current_password=payload.current_password,
            new_password=payload.new_password,
        )
    except InvalidCurrentPasswordError as exc:
        raise AppError(
            code="auth.current_password_incorrect",
            message="Current password is incorrect.",
            status_code=status.HTTP_400_BAD_REQUEST,
        ) from exc

    clear_auth_cookies(response)


router.include_router(protected_router)
