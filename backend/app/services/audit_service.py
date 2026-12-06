from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from app.db.models import AuditLogModel, AuditLogCreate
from app.db.models import AuditLog  # Pydantic model
from app.db.database import get_db


class AuditService:
    """Service for recording audit operations and security events"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def log_authentication_event(
        self,
        action: str,
        user_id: Optional[int] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        success: bool = True,
        details: Optional[Dict[str, Any]] = None
    ) -> AuditLog:
        """
        Rejestruje zdarzenia uwierzytelniania
        
        Args:
            action: Typ akcji (login_success, login_failed, logout, register, etc.)
            user_id: User ID (may be None for failed attempts)
            ip_address: User IP address
            user_agent: Browser user agent
            success: Whether the operation succeeded
            details: Extra details
        """
        audit_log = AuditLogModel(
            user_id=user_id,
            action=action,
            resource_type="user",
            ip_address=ip_address,
            user_agent=user_agent,
            success=success,
            details=details or {},
            created_at=datetime.utcnow()
        )
        
        self.db.add(audit_log)
        self.db.commit()
        self.db.refresh(audit_log)
        
        return audit_log
    
    def log_resource_access(
        self,
        user_id: int,
        action: str,
        resource_type: str,
        resource_id: int,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        success: bool = True,
        details: Optional[Dict[str, Any]] = None
    ) -> AuditLog:
        """
        Records resource access
        
        Args:
            user_id: User ID
            action: Typ akcji (read, write, delete, etc.)
            resource_type: Typ zasobu (article, fact, entity, etc.)
            resource_id: ID zasobu
            ip_address: User IP address
            user_agent: Browser user agent
            success: Whether the operation succeeded
            details: Extra details
        """
        audit_log = AuditLogModel(
            user_id=user_id,
            action=f"{action}_{resource_type}",
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
            user_agent=user_agent,
            success=success,
            details=details or {},
            created_at=datetime.utcnow()
        )
        
        self.db.add(audit_log)
        self.db.commit()
        self.db.refresh(audit_log)
        
        return audit_log
    
    def log_security_event(
        self,
        action: str,
        user_id: Optional[int] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        success: bool = False,
        details: Optional[Dict[str, Any]] = None
    ) -> AuditLog:
        """
        Records security events
        
        Args:
            action: Typ zdarzenia (suspicious_activity, brute_force_attempt, etc.)
            user_id: User ID (if known)
            ip_address: Adres IP
            user_agent: Browser user agent
            success: Whether the violation succeeded (usually False)
            details: Extra details
        """
        audit_log = AuditLogModel(
            user_id=user_id,
            action=action,
            resource_type="security",
            ip_address=ip_address,
            user_agent=user_agent,
            success=success,
            details=details or {},
            created_at=datetime.utcnow()
        )
        
        self.db.add(audit_log)
        self.db.commit()
        self.db.refresh(audit_log)
        
        return audit_log
    
    def get_user_audit_logs(
        self,
        user_id: int,
        limit: int = 100,
        offset: int = 0
    ) -> list[AuditLog]:
        """Returns audit logs for a given user"""
        return (
            self.db.query(AuditLogModel)
            .filter(AuditLogModel.user_id == user_id)
            .order_by(AuditLogModel.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )
    
    def get_security_events(
        self,
        limit: int = 100,
        offset: int = 0,
        success_only: Optional[bool] = None
    ) -> list[AuditLog]:
        """Returns security events"""
        query = (
            self.db.query(AuditLogModel)
            .filter(AuditLogModel.resource_type == "security")
        )
        
        if success_only is not None:
            query = query.filter(AuditLogModel.success == success_only)
        
        return (
            query
            .order_by(AuditLogModel.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )
    
    def get_failed_login_attempts(
        self,
        ip_address: Optional[str] = None,
        user_id: Optional[int] = None,
        hours: int = 24
    ) -> list[AuditLog]:
        """Returns failed login attempts from the last X hours"""
        from datetime import timedelta
        
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        
        query = (
            self.db.query(AuditLogModel)
            .filter(
                AuditLogModel.action == "login_failed",
                AuditLogModel.success == False,
                AuditLogModel.created_at >= cutoff_time
            )
        )
        
        if ip_address:
            query = query.filter(AuditLogModel.ip_address == ip_address)
        
        if user_id:
            query = query.filter(AuditLogModel.user_id == user_id)
        
        return query.order_by(AuditLogModel.created_at.desc()).all()


def get_audit_service(db: Session = None) -> AuditService:
    """Factory function that creates an AuditService instance"""
    if db is None:
        db = next(get_db())
    return AuditService(db)