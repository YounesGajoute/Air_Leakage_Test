"""
Permission checking middleware and dependencies for API routes
"""
from typing import Optional
from fastapi import HTTPException, Depends, Header
from core.roles import get_role_manager
from api.routes.auth import get_current_user


async def require_role(min_role: str, user: dict = Depends(get_current_user)):
    """
    Dependency to require a minimum role level for route access.
    
    Args:
        min_role: Minimum role required (OPERATOR, MAINTENANCE, ADMIN)
        user: Current authenticated user (from get_current_user dependency)
    
    Returns:
        dict: User information if access granted
    
    Raises:
        HTTPException: 403 if user doesn't have required role
    """
    role_manager = get_role_manager()
    
    # Get user's role
    user_role = user.get('role', 'NONE')
    
    # Check if user's role level is sufficient
    user_level = role_manager.get_role_level(user_role)
    required_level = role_manager.get_role_level(min_role)
    
    if user_level < required_level:
        raise HTTPException(
            status_code=403,
            detail=f"Insufficient permissions. Required role: {min_role}, Current role: {user_role}"
        )
    
    return user


async def require_admin(user: dict = Depends(get_current_user)):
    """Dependency to require ADMIN role"""
    return await require_role("ADMIN", user)


async def require_maintenance(user: dict = Depends(get_current_user)):
    """Dependency to require MAINTENANCE or higher role"""
    return await require_role("MAINTENANCE", user)


async def require_operator(user: dict = Depends(get_current_user)):
    """Dependency to require OPERATOR or higher role"""
    return await require_role("OPERATOR", user)


def check_permission(permission: str, user: dict) -> bool:
    """
    Check if user has a specific permission.
    
    Args:
        permission: Permission name to check
        user: User information dict
    
    Returns:
        bool: True if user has permission
    """
    role_manager = get_role_manager()
    username = user.get('username')
    user_role = user.get('role', 'NONE')
    
    if not username:
        return False
    
    # Check permission using RoleManager
    return role_manager.check_permission(username, permission)

