from datetime import timedelta
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..db.database import get_db
from ..db.models import (
    User, UserCreate, UserUpdate, UserLogin, Token, 
    UserModel, UserRole
)
from ..services.auth_service import auth_service, ACCESS_TOKEN_EXPIRE_MINUTES

router = APIRouter(prefix="/auth", tags=["authentication"])

@router.post("/register", response_model=User, status_code=status.HTTP_201_CREATED)
async def register_user(
    user_create: UserCreate,
    db: Session = Depends(get_db)
):
    """Registers a new user"""
    try:
        user = auth_service.create_user(db, user_create)
        return user
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error while creating the user"
        )

@router.post("/login", response_model=Token)
async def login_user(
    user_login: UserLogin,
    db: Session = Depends(get_db)
):
    """Logs a user in"""
    user = auth_service.authenticate_user(db, user_login.username, user_login.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create the access token
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth_service.create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,  # w sekundach
        "user": user
    }

# The UI runs without a login screen, so /me returns a fixed demo administrator.
DEMO_USER = {
    "id": 1,
    "username": "demo_user",
    "email": "demo@example.com",
    "full_name": "Demo Administrator",
    "role": "administrator",
    "is_active": True,
    "is_verified": True,
    "created_at": "2024-01-01T00:00:00",
    "updated_at": "2024-01-01T00:00:00",
    "last_login": "2024-01-01T00:00:00",
}


@router.get("/me", response_model=User)
async def get_current_user_info():
    """Returns the currently logged-in user"""
    # Returns the demo user
    return DEMO_USER

@router.put("/me", response_model=User)
async def update_current_user(
    user_update: UserUpdate,
    db: Session = Depends(get_db)
):
    """Updates the currently logged-in user"""
    # Returns the demo user
    return DEMO_USER

@router.post("/logout")
async def logout_user():
    """Logs the user out"""
    return {"message": "Logged out"}

# User management endpoints

@router.get("/users", response_model=List[User])
async def get_all_users(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Lists all users"""
    users = auth_service.get_all_users(db, skip=skip, limit=limit)
    return users

@router.get("/users/{user_id}", response_model=User)
async def get_user_by_id(
    user_id: int,
    db: Session = Depends(get_db)
):
    """Returns a user by ID"""
    user = auth_service.get_user_by_id(db, user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return user

@router.put("/users/{user_id}", response_model=User)
async def update_user_by_admin(
    user_id: int,
    user_update: UserUpdate,
    db: Session = Depends(get_db)
):
    """Updates a user"""
    update_data = user_update.dict(exclude_unset=True)
    updated_user = auth_service.update_user(db, user_id, update_data)
    
    if not updated_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return updated_user

@router.delete("/users/{user_id}")
async def delete_user_by_admin(
    user_id: int,
    db: Session = Depends(get_db)
):
    """Deletes a user (soft delete)"""
    success = auth_service.delete_user(db, user_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return {"message": "User deleted"}

@router.post("/users", response_model=User, status_code=status.HTTP_201_CREATED)
async def create_user_by_admin(
    user_create: UserCreate,
    db: Session = Depends(get_db)
):
    """Creates a new user"""
    try:
        user = auth_service.create_user(db, user_create)
        return user
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error while creating the user"
        )