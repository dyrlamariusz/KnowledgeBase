"""
FastAPI dependencies
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
from app.db.database import get_db
from app.db.database_models import User
from sqlalchemy.orm import Session

security = HTTPBearer()

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """
    Returns the current user based on the JWT
    
    Args:
        credentials: Credentials from the Authorization header
        db: Database session
        
    Returns:
        The user object
        
    Raises:
        HTTPException: If the token is invalid
    """
    # TODO: implement JWT verification
    # For now this returns the default user
    user = db.query(User).filter(User.id == 1).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization token"
        )
    return user

def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """
    Returns the current user (optional)
    
    Args:
        credentials: Credentials from the Authorization header
        db: Database session
        
    Returns:
        The user object or None
    """
    if not credentials:
        return None
    
    try:
        return get_current_user(credentials, db)
    except HTTPException:
        return None
