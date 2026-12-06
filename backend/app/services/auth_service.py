from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from ..db.models import UserModel, UserCreate, UserLogin, UserRole
from ..db.database import get_db

# Security configuration
import os

# Set JWT_SECRET_KEY in the environment (see .env.example); the fallback is for local development only.
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "local-development-only-change-me")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Bearer token security
security = HTTPBearer()

class AuthService:
    """Authentication and authorisation service"""
    
    def __init__(self):
        self.pwd_context = pwd_context
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verifies a password"""
        return self.pwd_context.verify(plain_password, hashed_password)
    
    def get_password_hash(self, password: str) -> str:
        """Hashes a password"""
        return self.pwd_context.hash(password)
    
    def create_access_token(self, data: dict, expires_delta: Optional[timedelta] = None) -> str:
        """Creates a JWT"""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
        return encoded_jwt
    
    def verify_token(self, token: str) -> Optional[str]:
        """Verifies a JWT and returns the username"""
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            username: str = payload.get("sub")
            if username is None:
                return None
            return username
        except JWTError:
            return None
    
    def get_user_by_username(self, db: Session, username: str) -> Optional[UserModel]:
        """Returns a user by username"""
        return db.query(UserModel).filter(UserModel.username == username).first()
    
    def get_user_by_email(self, db: Session, email: str) -> Optional[UserModel]:
        """Returns a user by email"""
        return db.query(UserModel).filter(UserModel.email == email).first()
    
    def get_user_by_id(self, db: Session, user_id: int) -> Optional[UserModel]:
        """Returns a user by ID"""
        return db.query(UserModel).filter(UserModel.id == user_id).first()
    
    def authenticate_user(self, db: Session, username: str, password: str) -> Optional[UserModel]:
        """Authenticates a user"""
        user = self.get_user_by_username(db, username)
        if not user:
            return None
        if not self.verify_password(password, user.hashed_password):
            return None
        if not user.is_active:
            return None
        
        # Update the last login time
        user.last_login = datetime.utcnow()
        db.commit()
        
        return user
    
    def create_user(self, db: Session, user_create: UserCreate) -> UserModel:
        """Creates a new user"""
        # Check whether the user already exists
        if self.get_user_by_username(db, user_create.username):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A user with this username already exists"
            )
        
        if self.get_user_by_email(db, user_create.email):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A user with this email already exists"
            )
        
        # Hash the password
        hashed_password = self.get_password_hash(user_create.password)
        
        # Create the user
        db_user = UserModel(
            username=user_create.username,
            email=user_create.email,
            full_name=user_create.full_name,
            hashed_password=hashed_password,
            role=user_create.role,
            is_active=True,
            is_verified=False,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        
        return db_user
    
    def update_user(self, db: Session, user_id: int, user_update: dict) -> Optional[UserModel]:
        """Updates user data"""
        user = self.get_user_by_id(db, user_id)
        if not user:
            return None
        
        for field, value in user_update.items():
            if hasattr(user, field) and value is not None:
                setattr(user, field, value)
        
        user.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(user)
        
        return user
    
    def delete_user(self, db: Session, user_id: int) -> bool:
        """Deletes a user (soft delete - sets is_active to False)"""
        user = self.get_user_by_id(db, user_id)
        if not user:
            return False
        
        user.is_active = False
        user.updated_at = datetime.utcnow()
        db.commit()
        
        return True
    
    def get_all_users(self, db: Session, skip: int = 0, limit: int = 100):
        """Returns all users"""
        return db.query(UserModel).offset(skip).limit(limit).all()
    
    def has_permission(self, user: UserModel, required_role: UserRole) -> bool:
        """Checks whether the user has the required permissions"""
        role_hierarchy = {
            UserRole.USER: 1,
            UserRole.EDITOR: 2,
            UserRole.ADMINISTRATOR: 3
        }
        
        user_level = role_hierarchy.get(user.role, 0)
        required_level = role_hierarchy.get(required_role, 0)
        
        return user_level >= required_level

# Singleton instance
auth_service = AuthService()