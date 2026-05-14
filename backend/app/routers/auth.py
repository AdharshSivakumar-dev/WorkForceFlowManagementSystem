import secrets
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import hash_password, verify_password, create_access_token, create_refresh_token, decode_token
from app.core.dependencies import get_current_user
from app.models.user import User
from app.models.password_reset import PasswordResetToken
from app.schemas.auth import (
    SignupRequest, LoginRequest, TokenResponse, ForgotPasswordRequest,
    ResetPasswordRequest, UserResponse, RefreshTokenRequest, UserUpdateRequest,
    ChangePasswordRequest,
)
from app.services.email_service import send_welcome_email, send_password_reset_email
from app.services.activity_service import log_activity

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/signup", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def signup(req: SignupRequest, db: Session = Depends(get_db)):
    """Register a new user."""
    # Check if email already exists
    existing = db.query(User).filter(User.email == req.email.lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    # Create user - defaults to employee role for security
    user = User(
        email=req.email.lower(),
        password_hash=hash_password(req.password),
        first_name=req.first_name,
        last_name=req.last_name,
        role="employee",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # Log activity
    log_activity(db, user.id, "User registered", "user", user.id)

    # Send welcome email (non-blocking, errors logged)
    try:
        send_welcome_email(db, user.email, user.full_name, user.id)
    except Exception:
        pass

    # Generate tokens
    token_data = {"sub": str(user.id), "email": user.email, "role": user.role}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=UserResponse.model_validate(user),
    )


@router.post("/login", response_model=TokenResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate user and return tokens."""
    user = db.query(User).filter(User.email == req.email.lower()).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated. Contact your administrator.",
        )

    # Log activity
    log_activity(db, user.id, "User logged in", "user", user.id)

    token_data = {"sub": str(user.id), "email": user.email, "role": user.role}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user=UserResponse.model_validate(user),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(req: RefreshTokenRequest, db: Session = Depends(get_db)):
    """Refresh access token using a valid refresh token."""
    payload = decode_token(req.refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    user = db.query(User).filter(User.id == payload.get("sub")).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or deactivated",
        )

    token_data = {"sub": str(user.id), "email": user.email, "role": user.role}
    access_token = create_access_token(token_data)
    new_refresh_token = create_refresh_token(token_data)

    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh_token,
        user=UserResponse.model_validate(user),
    )


@router.post("/forgot-password")
def forgot_password(req: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """Send password reset email with a unique token (expires in 15 minutes)."""
    user = db.query(User).filter(User.email == req.email.lower()).first()

    # Always return success to prevent email enumeration
    if not user:
        return {"message": "If an account exists with this email, a reset link has been sent."}

    # Invalidate all existing unused tokens for this user
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.is_used == False,
    ).update({"is_used": True})

    # Generate new token
    token = secrets.token_urlsafe(32)
    reset_token = PasswordResetToken(
        user_id=user.id,
        token=token,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=15),
    )
    db.add(reset_token)
    db.commit()

    # Send email
    try:
        send_password_reset_email(db, user.email, user.full_name, token, user.id)
    except Exception:
        pass

    log_activity(db, user.id, "Password reset requested", "user", user.id)

    return {"message": "If an account exists with this email, a reset link has been sent."}


@router.post("/reset-password")
def reset_password(req: ResetPasswordRequest, db: Session = Depends(get_db)):
    """Reset password using a valid reset token."""
    reset_token = db.query(PasswordResetToken).filter(
        PasswordResetToken.token == req.token,
    ).first()

    if not reset_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid reset token",
        )

    if reset_token.is_used:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This reset token has already been used",
        )

    if reset_token.is_expired:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This reset token has expired. Please request a new one.",
        )

    # Update password
    user = db.query(User).filter(User.id == reset_token.user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    user.password_hash = hash_password(req.new_password)

    # Invalidate the token immediately
    reset_token.is_used = True

    db.commit()

    log_activity(db, user.id, "Password reset completed", "user", user.id)

    return {"message": "Password has been reset successfully. You can now log in with your new password."}


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """Get current authenticated user's profile."""
    return UserResponse.model_validate(current_user)


@router.put("/me", response_model=UserResponse)
def update_me(req: UserUpdateRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Update current user's profile."""
    if req.first_name is not None:
        current_user.first_name = req.first_name
    if req.last_name is not None:
        current_user.last_name = req.last_name
    if req.avatar_url is not None:
        current_user.avatar_url = req.avatar_url

    db.commit()
    db.refresh(current_user)

    log_activity(db, current_user.id, "Profile updated", "user", current_user.id)

    return UserResponse.model_validate(current_user)


@router.post("/change-password")
def change_password(req: ChangePasswordRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Change current user's password."""
    if not verify_password(req.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    current_user.password_hash = hash_password(req.new_password)
    db.commit()

    log_activity(db, current_user.id, "Password changed", "user", current_user.id)

    return {"message": "Password changed successfully"}


@router.get("/users/unemployed", response_model=list[UserResponse])
def get_unemployed_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get users who do not have an employee profile yet."""
    from app.models.employee import Employee
    # Subquery for users with employee profiles
    employed_user_ids = db.query(Employee.user_id).subquery()
    users = db.query(User).filter(
        User.is_active == True,
        ~User.id.in_(employed_user_ids)
    ).order_by(User.first_name).all()
    return [UserResponse.model_validate(u) for u in users]


@router.get("/users", response_model=list[UserResponse])
def get_all_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all users (for admin/HR to assign employees, chat, etc.)."""
    users = db.query(User).filter(User.is_active == True).order_by(User.first_name).all()
    return [UserResponse.model_validate(u) for u in users]
