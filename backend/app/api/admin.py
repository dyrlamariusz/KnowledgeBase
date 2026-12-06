from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Dict, Any
import psutil
import time
import os
from datetime import datetime, timedelta
import shutil
import sqlite3
import json
import logging

from ..db.database import get_db
from ..db.models import UserModel, ArticleModel, FactModel, EntityModel, RelationModel
from ..schemas.system_settings import SystemSettingsResponse, SystemSettingsUpdate
from ..core.config import settings
from ..services.sql_graph_service import get_sql_graph_service
from ..services.fact_service import FactService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/admin", tags=["admin"])

@router.get("/system-stats")
async def get_system_stats(
    db: Session = Depends(get_db)
):
    """Returns application statistics"""
    try:
        # Application statistics instead of host metrics
        articles_count = db.query(func.count(ArticleModel.id)).scalar()
        facts_count = db.query(func.count(FactModel.id)).scalar()
        entities_count = db.query(func.count(EntityModel.id)).scalar()
        relations_count = db.query(func.count(RelationModel.id)).scalar()
        users_count = db.query(func.count(UserModel.id)).scalar()
        
        # Activity statistics (last 30 days)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent_articles = db.query(func.count(ArticleModel.id)).filter(
            ArticleModel.created_at >= thirty_days_ago
        ).scalar()
        
        recent_users = db.query(func.count(UserModel.id)).filter(
            UserModel.created_at >= thirty_days_ago
        ).scalar()
        
        # Database size
        db_path = "app.db"
        db_size_mb = 0
        if os.path.exists(db_path):
            db_size_mb = round(os.path.getsize(db_path) / (1024 * 1024), 2)
        
        # Application status
        app_status = "healthy"
        if articles_count == 0:
            app_status = "no_content"
        elif users_count == 1:  # only the admin
            app_status = "setup_needed"
        
        # Host metrics for the dashboard tiles
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        uptime_seconds = int(time.time() - psutil.boot_time())
        gb = 1024 ** 3

        return {
            "app_status": app_status,
            "system_status": "healthy" if app_status == "healthy" else "warning",
            "cpu_usage_percent": psutil.cpu_percent(interval=0.2),
            "cpu_count": psutil.cpu_count(),
            "memory_usage_percent": memory.percent,
            "memory_used_gb": round(memory.used / gb, 1),
            "memory_total_gb": round(memory.total / gb, 1),
            "disk_usage_percent": disk.percent,
            "disk_used_gb": round(disk.used / gb, 1),
            "disk_total_gb": round(disk.total / gb, 1),
            "uptime": f"{uptime_seconds // 86400}d {uptime_seconds % 86400 // 3600}h {uptime_seconds % 3600 // 60}m",
            "total_articles": articles_count,
            "total_facts": facts_count,
            "total_entities": entities_count,
            "total_relations": relations_count,
            "total_users": users_count,
            "recent_articles_30d": recent_articles,
            "recent_users_30d": recent_users,
            "database_size_mb": db_size_mb,
            "knowledge_graph_density": round(relations_count / max(entities_count, 1), 2),
            "avg_facts_per_article": round(facts_count / max(articles_count, 1), 2)
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error while fetching application statistics: {str(e)}"
        )

@router.get("/users-stats")
async def get_users_stats(
    db: Session = Depends(get_db)
):
    """Returns detailed user statistics"""
    try:
        # Total number of users
        total_users = db.query(func.count(UserModel.id)).scalar()
        
        # Users by role
        admin_users = db.query(func.count(UserModel.id)).filter(UserModel.role == "administrator").scalar()
        editor_users = db.query(func.count(UserModel.id)).filter(UserModel.role == "editor").scalar()
        regular_users = db.query(func.count(UserModel.id)).filter(UserModel.role == "user").scalar()
        
        # Active users (logged in during the last 7 days)
        week_ago = datetime.utcnow() - timedelta(days=7)
        active_users = db.query(func.count(UserModel.id)).filter(
            UserModel.last_login >= week_ago
        ).scalar()
        
        # New users in the last month
        month_ago = datetime.utcnow() - timedelta(days=30)
        new_users_month = db.query(func.count(UserModel.id)).filter(
            UserModel.created_at >= month_ago
        ).scalar()
        
        # Verified users
        verified_users = db.query(func.count(UserModel.id)).filter(
            UserModel.is_verified == True
        ).scalar()
        
        # Inactive users
        inactive_users = db.query(func.count(UserModel.id)).filter(
            UserModel.is_active == False
        ).scalar()
        
        return {
            "total_users": total_users,
            "active_users_7d": active_users,
            "admin_users": admin_users,
            "editor_users": editor_users,
            "regular_users": regular_users,
            "new_users_30d": new_users_month,
            "verified_users": verified_users,
            "inactive_users": inactive_users,
            "verification_rate": round((verified_users / max(total_users, 1)) * 100, 1),
            "activity_rate": round((active_users / max(total_users, 1)) * 100, 1)
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error while fetching user statistics: {str(e)}"
        )

@router.get("/database-stats")
async def get_database_stats(
    db: Session = Depends(get_db)
):
    """Returns database statistics"""
    try:
        # Record counts per table
        articles_count = db.query(func.count(ArticleModel.id)).scalar()
        facts_count = db.query(func.count(FactModel.id)).scalar()
        entities_count = db.query(func.count(EntityModel.id)).scalar()
        relations_count = db.query(func.count(RelationModel.id)).scalar()
        users_count = db.query(func.count(UserModel.id)).scalar()
        
        # Database size
        db_path = "app.db"  # Path to the SQLite database
        db_size_mb = 0
        if os.path.exists(db_path):
            db_size_mb = round(os.path.getsize(db_path) / (1024 * 1024), 2)
        
        return {
            "articles": articles_count,
            "facts": facts_count,
            "entities": entities_count,
            "relations": relations_count,
            "users": users_count,
            "database_size_mb": db_size_mb,
            "total_records": articles_count + facts_count + entities_count + relations_count + users_count
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error while fetching database statistics: {str(e)}"
        )


@router.get("/graph/status")
async def graph_status(db: Session = Depends(get_db)):
    """Checks the connection to the knowledge graph"""
    try:
        graph_service = get_sql_graph_service(db)
        is_connected = graph_service.test_connection()
        return {
            "status": "connected" if is_connected else "disconnected",
            "message": "Knowledge graph is available" if is_connected else "No connection to the knowledge graph"
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Error while checking the connection: {str(e)}"
        }


@router.post("/graph/rebuild")
async def rebuild_graph(db: Session = Depends(get_db)):
    """Rebuilds the knowledge graph from existing facts using the new relation types"""
    try:
        from app.services.fact_extraction_service import FactExtractionService
        from app.services.graph_update_service import graph_update_service
        from app.db.models import FactModel
        
        fact_service = FactService(db)
        fact_extraction_service = FactExtractionService()
        
        # Give graph_update_service a database session
        graph_update_service.set_db_session(db)
        
        # Check whether GraphUpdateService is enabled
        if not graph_update_service.is_enabled:
            raise HTTPException(status_code=503, detail="Graph update service is not available")
        
        # Load all existing facts from the database
        existing_facts = db.query(FactModel).all()
        
        # Use GraphUpdateService to update the graph with the existing facts
        result = graph_update_service.update_graph_from_facts(existing_facts)
        
        # Check whether GraphUpdateService reported an error
        if "error" in result:
            raise HTTPException(status_code=500, detail=f"Graph update service error: {result['error']}")
        
        return {
            "message": f"Rebuilt the graph with {result.get('relations_created', 0)} relations and {result.get('entities_created', 0)} entities",
            "entities_created": result.get('entities_created', 0),
            "relations_created": result.get('relations_created', 0),
            "total_facts_processed": len(existing_facts),
            "errors": result.get('errors', [])
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error while rebuilding the graph: {e}")
        raise HTTPException(status_code=500, detail=f"Error while rebuilding the graph: {str(e)}")


@router.get("/graph/stats")
async def graph_stats(db: Session = Depends(get_db)):
    """Returns knowledge graph statistics"""
    try:
        graph_service = get_sql_graph_service(db)
        
        # Read statistics from the graph service
        stats = graph_service.get_graph_statistics()
        
        return {
            "entities": stats.get("entity_count", 0),
            "relations": stats.get("relation_count", 0),
            "entity_types": stats.get("entity_types", {}),
            "relation_types": stats.get("relation_types", {}),
            "status": "connected"
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error while fetching graph statistics: {str(e)}"
        )


@router.post("/graph/seed-demo")
async def graph_seed_demo(variant: str = "medium", db: Session = Depends(get_db)):
    """Adds an extended set of sample graph data

    variant: small | medium | large
    """
    try:
        graph_service = get_sql_graph_service(db)
        
        # Add sample entities
        entities = []
        if variant == "small":
            entity_data = [
                ("Jan Kowalski", "PERSON"),
                ("Warszawa", "LOCATION"),
                ("Python", "TECHNOLOGY")
            ]
        elif variant == "medium":
            entity_data = [
                ("Jan Kowalski", "PERSON"),
                ("Anna Nowak", "PERSON"),
                ("Warszawa", "LOCATION"),
                ("Krakow", "LOCATION"),
                ("Python", "TECHNOLOGY"),
                ("JavaScript", "TECHNOLOGY"),
                ("Uniwersytet Warszawski", "ORGANIZATION")
            ]
        else:  # large
            entity_data = [
                ("Jan Kowalski", "PERSON"),
                ("Anna Nowak", "PERSON"),
                ("Piotr Wisniewski", "PERSON"),
                ("Warszawa", "LOCATION"),
                ("Krakow", "LOCATION"),
                ("Gdansk", "LOCATION"),
                ("Python", "TECHNOLOGY"),
                ("JavaScript", "TECHNOLOGY"),
                ("React", "TECHNOLOGY"),
                ("Uniwersytet Warszawski", "ORGANIZATION"),
                ("Google", "ORGANIZATION"),
                ("Microsoft", "ORGANIZATION")
            ]
        
        for name, entity_type in entity_data:
            entity_id = graph_service.upsert_entity(name=name, entity_type=entity_type)
            entities.append(entity_id)
        
        # Add sample relations
        relations_count = 0
        if len(entities) >= 2:
            # Add a few sample relations
            for i in range(0, len(entities) - 1, 2):
                if i + 1 < len(entities):
                    graph_service.upsert_relation(
                        source_id=entities[i],
                        target_id=entities[i + 1],
                        relation_type="related_to",
                        weight=0.8
                    )
                    relations_count += 1
        
        return {
            "variant": variant,
            "message": f"Added sample graph data ({variant})",
            "details": {
                "entities_added": len(entities),
                "relations_added": relations_count
            }
        }
    except Exception as e:
        logger.error(f"Error while adding sample data: {e}")
        raise HTTPException(
            status_code=500, 
            detail=f"Error while adding sample data: {str(e)}"
        )

# Global variable that holds the maintenance mode state
maintenance_mode = False

@router.get("/maintenance-status")
async def get_maintenance_status():
    """Returns the maintenance mode status"""
    return {"maintenance_mode": maintenance_mode}

@router.post("/maintenance/enable")
async def enable_maintenance_mode():
    """Enables maintenance mode"""
    global maintenance_mode
    maintenance_mode = True
    return {"message": "Maintenance mode enabled", "maintenance_mode": True}

@router.post("/maintenance/disable")
async def disable_maintenance_mode():
    """Disables maintenance mode"""
    global maintenance_mode
    maintenance_mode = False
    return {"message": "Maintenance mode disabled", "maintenance_mode": False}

@router.post("/backup/create")
async def create_backup():
    """Creates a database backup"""
    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"backup_{timestamp}.db"
        backup_path = f"backups/{backup_filename}"
        
        # Create the backups directory if it does not exist
        os.makedirs("backups", exist_ok=True)
        
        # Copy the database
        if os.path.exists("app.db"):
            shutil.copy2("app.db", backup_path)
            backup_size_mb = round(os.path.getsize(backup_path) / (1024 * 1024), 2)
            
            return {
                "message": "Backup created successfully",
                "backup_filename": backup_filename,
                "backup_path": backup_path,
                "backup_size_mb": backup_size_mb,
                "created_at": datetime.now().isoformat()
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Database file not found"
            )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error while creating the backup: {str(e)}"
        )

@router.get("/backups/list")
async def list_backups():
    """Lists available backups"""
    try:
        backups_dir = "backups"
        if not os.path.exists(backups_dir):
            return {"backups": []}
        
        backups = []
        for filename in os.listdir(backups_dir):
            if filename.endswith('.db'):
                filepath = os.path.join(backups_dir, filename)
                stat = os.stat(filepath)
                backups.append({
                    "filename": filename,
                    "size_mb": round(stat.st_size / (1024 * 1024), 2),
                    "created_at": datetime.fromtimestamp(stat.st_ctime).isoformat()
                })
        
        # Sort by creation date (newest first)
        backups.sort(key=lambda x: x['created_at'], reverse=True)
        
        return {"backups": backups}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error while listing backups: {str(e)}"
        )


# System Settings Endpoints
@router.get("/system-settings", response_model=SystemSettingsResponse)
async def get_system_settings():
    """Returns the current system settings"""
    try:
        return SystemSettingsResponse(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            max_tokens=settings.MAX_TOKENS,
            similarity_threshold=settings.SIMILARITY_THRESHOLD,
            top_k_results=settings.TOP_K_RESULTS,
            max_search_results=settings.MAX_SEARCH_RESULTS,
            search_timeout=settings.SEARCH_TIMEOUT,
            temperature=settings.TEMPERATURE,
            max_response_length=settings.MAX_RESPONSE_LENGTH,
            cache_ttl=settings.CACHE_TTL,
            batch_size=settings.BATCH_SIZE
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error while fetching system settings: {str(e)}"
        )


@router.put("/system-settings", response_model=SystemSettingsResponse)
async def update_system_settings(
    settings_update: SystemSettingsUpdate
):
    """Updates the system settings"""
    try:
        # Path to the .env file
        env_file_path = ".env"
        
        # Read existing environment variables from the .env file
        env_vars = {}
        if os.path.exists(env_file_path):
            with open(env_file_path, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        env_vars[key] = value
        
        # Update environment variables from the submitted data
        update_data = settings_update.model_dump(exclude_unset=True)
        
        for field_name, value in update_data.items():
            env_key = field_name.upper()
            env_vars[env_key] = str(value)
            # Also update them in the running process
            os.environ[env_key] = str(value)
            setattr(settings, env_key, value)
        
        # Write the updated variables to the .env file
        with open(env_file_path, 'w') as f:
            for key, value in env_vars.items():
                f.write(f"{key}={value}\n")
        
        # Return the updated settings
        return SystemSettingsResponse(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            max_tokens=settings.MAX_TOKENS,
            similarity_threshold=settings.SIMILARITY_THRESHOLD,
            top_k_results=settings.TOP_K_RESULTS,
            max_search_results=settings.MAX_SEARCH_RESULTS,
            search_timeout=settings.SEARCH_TIMEOUT,
            temperature=settings.TEMPERATURE,
            max_response_length=settings.MAX_RESPONSE_LENGTH,
            cache_ttl=settings.CACHE_TTL,
            batch_size=settings.BATCH_SIZE
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error while updating system settings: {str(e)}"
        )


@router.post("/system-settings/reset")
async def reset_system_settings():
    """Resets the system settings to their defaults"""
    try:
        # Default values
        default_settings = {
            "CHUNK_SIZE": "1000",
            "CHUNK_OVERLAP": "200",
            "MAX_TOKENS": "4000",
            "SIMILARITY_THRESHOLD": "0.7",
            "TOP_K_RESULTS": "5",
            "MAX_SEARCH_RESULTS": "10",
            "SEARCH_TIMEOUT": "30",
            "TEMPERATURE": "0.7",
            "MAX_RESPONSE_LENGTH": "2000",
            "CACHE_TTL": "3600",
            "BATCH_SIZE": "10"
        }
        
        # Path to the .env file
        env_file_path = ".env"
        
        # Read existing environment variables
        env_vars = {}
        if os.path.exists(env_file_path):
            with open(env_file_path, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        env_vars[key] = value
        
        # Reset to the default values
        for key, value in default_settings.items():
            env_vars[key] = value
            os.environ[key] = value
            setattr(settings, key, int(value) if value.isdigit() else float(value) if '.' in value else value)
        
        # Save to the .env file
        with open(env_file_path, 'w') as f:
            for key, value in env_vars.items():
                f.write(f"{key}={value}\n")
        
        return {"message": "System settings were reset to their defaults"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error while resetting system settings: {str(e)}"
        )