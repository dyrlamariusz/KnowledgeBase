from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from typing import Optional

from ..db.database import get_db
from ..db.models import UserModel, UserRole
from ..services.auth_service import auth_service

security = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> UserModel:
    """Returns the current user from the JWT"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        # Read the token from the Authorization header
        token = credentials.credentials
        username = auth_service.verify_token(token)
        
        if username is None:
            raise credentials_exception
            
    except Exception:
        raise credentials_exception
    
    # Load the user from the database
    user = auth_service.get_user_by_username(db, username=username)
    if user is None:
        raise credentials_exception
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User account is inactive"
        )
    
    return user

async def get_current_active_user(
    current_user: UserModel = Depends(get_current_user)
) -> UserModel:
    """Returns the current active user"""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User account is inactive"
        )
    return current_user

def require_role(required_role: UserRole):
    """Dependency that requires a specific user role"""
    def role_checker(current_user: UserModel = Depends(get_current_active_user)) -> UserModel:
        if not auth_service.has_permission(current_user, required_role):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions"
            )
        return current_user
    return role_checker

# Aliases for the roles
require_user = require_role(UserRole.USER)
require_editor = require_role(UserRole.EDITOR)
require_admin = require_role(UserRole.ADMINISTRATOR)

async def optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
    db: Session = Depends(get_db)
) -> Optional[UserModel]:
    """Returns the user if authenticated - does not require authentication"""
    if not credentials:
        return None
    
    try:
        token = credentials.credentials
        username = auth_service.verify_token(token)
        
        if username is None:
            return None
            
        user = auth_service.get_user_by_username(db, username=username)
        if user and user.is_active:
            return user
            
    except Exception:
        pass
    
    return None