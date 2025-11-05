"""
Authentication API routes using core.roles.RoleManager
"""
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

import sys
import os

# Add backend directory to path to import database module
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, backend_dir)

from database.database import UnifiedUserDB, get_unified_database
from core.roles import get_role_manager

router = APIRouter(prefix="/api/auth", tags=["authentication"])

# Session storage removed - no longer using tokens

# Import permission middleware for admin-only endpoints
try:
    from api.middleware.permissions import require_admin
    PERMISSIONS_AVAILABLE = True
except ImportError:
    PERMISSIONS_AVAILABLE = False
    async def require_admin():
        return {}


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    status: str
    user_id: str
    username: str
    role: str


class UserInfo(BaseModel):
    id: str
    username: str
    id_number: str
    role: str
    is_active: bool = True
    created_at: Optional[str] = None
    last_login: Optional[str] = None


class AuthMeResponse(BaseModel):
    status: str
    user: UserInfo


class RoleInfo(BaseModel):
    name: str
    level: int
    permissions: list
    tabs: list


class RolesResponse(BaseModel):
    status: str
    roles: list[RoleInfo]


# Token generation removed - no longer using tokens


def get_user_db() -> UnifiedUserDB:
    """Dependency to get UnifiedUserDB instance (for backward compatibility)"""
    return UnifiedUserDB()


def get_role_manager_instance():
    """Dependency to get RoleManager instance"""
    return get_role_manager()


async def get_current_user(
    role_manager = Depends(get_role_manager_instance)
) -> dict:
    """Dependency to get current authenticated user - token authentication disabled"""
    import logging
    logger = logging.getLogger('auth')
    
    # Token authentication disabled - get current user from RoleManager directly
    try:
        user_info = role_manager.get_current_user_info()
        if user_info:
            logger.debug(f"Current user: {user_info.get('username')} with role: {user_info.get('role')}")
            return user_info
        
        # Fallback: return a default user if no current user is set
        # This allows the system to work without token-based authentication
        logger.debug("No current user set, using default authentication bypass")
        return {
            'id': '0',
            'username': 'system',
            'id_number': '',
            'role': 'ADMIN',
            'is_active': True
        }
    except Exception as e:
        logger.debug(f"Error getting current user info: {e}, using default")
        # Return default user on any error
        return {
            'id': '0',
            'username': 'system',
            'id_number': '',
            'role': 'ADMIN',
            'is_active': True
        }


async def get_optional_user(
    role_manager = Depends(get_role_manager_instance)
) -> Optional[dict]:
    """Optional dependency to get current authenticated user - token authentication disabled"""
    # Token authentication disabled - get current user from RoleManager directly
    try:
        user_info = role_manager.get_current_user_info()
        return user_info
    except Exception:
        return None


@router.post("/login", response_model=LoginResponse)
async def login(
    credentials: LoginRequest,
    role_manager = Depends(get_role_manager_instance)
):
    """
    Authenticate user with username and password.
    Uses core.roles.RoleManager for authentication
    """
    try:
        # Trim whitespace from username and password
        username = credentials.username.strip() if credentials.username else ""
        password = credentials.password.strip() if credentials.password else ""
        
        # Validate inputs
        if not username or not password:
            raise HTTPException(
                status_code=400,
                detail="Username and password are required"
            )
        
        # Authenticate user using RoleManager (core module)
        role = role_manager.authenticate_user(username, password)
        
        if not role:
            # Log failed attempt for debugging
            import logging
            logger = logging.getLogger('auth')
            logger.warning(f"Failed login attempt for username: '{username}'")
            raise HTTPException(
                status_code=401,
                detail="Invalid username or password"
            )
        
        # Get user information from RoleManager
        user_info = role_manager.get_current_user_info()
        if not user_info:
            # Fallback: try to get user info directly
            user_info = role_manager.get_user_info(username)
        
        if not user_info:
            raise HTTPException(
                status_code=500,
                detail="User authenticated but user info not found"
            )
        
        return LoginResponse(
            status="success",
            user_id=str(user_info['id']),
            username=user_info['username'],
            role=role
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Authentication error: {str(e)}"
        )


@router.get("/me", response_model=UserInfo)
async def get_current_user_info(
    user: dict = Depends(get_current_user)
):
    """
    Get current authenticated user information.
    Returns User object directly (not wrapped) to match frontend expectations.
    """
    return UserInfo(
        id=str(user['id']),
        username=user['username'],
        id_number=user['id_number'],
        role=user['role'],
        is_active=True,  # Assuming active if user exists
        created_at=user.get('created_at'),
        last_login=user.get('last_login')
    )


@router.post("/logout")
async def logout(
    role_manager = Depends(get_role_manager_instance)
):
    """
    Logout user.
    Uses RoleManager for logout
    """
    # Logout from RoleManager
    role_manager.logout()
    
    return {
        "status": "success",
        "message": "Logged out successfully"
    }


@router.get("/roles", response_model=RolesResponse)
async def get_roles(
    role_manager = Depends(get_role_manager_instance)
):
    """
    Get available roles and their permissions.
    Uses RoleManager to get role information
    """
    try:
        # Get roles from RoleManager
        available_roles = role_manager.get_available_roles()
        
        roles = []
        for role_name in available_roles:
            # Get role permissions from user_db (via RoleManager)
            try:
                # RoleManager accesses role permissions through user_db
                role_permissions = role_manager.user_db.get_role_permissions(role_name)
                
                # If not found in database, use defaults
                if not role_permissions:
                    # Default role configurations
                    default_permissions = {
                        "OPERATOR": {
                            "level": 1,
                            "permissions": ["test_start", "test_stop"],
                            "tabs": ["login", "main"]
                        },
                        "MAINTENANCE": {
                            "level": 2,
                            "permissions": ["test_start", "test_stop", "calibration", "settings"],
                            "tabs": ["login", "main", "settings", "calibration"]
                        },
                        "ADMIN": {
                            "level": 3,
                            "permissions": ["*"],
                            "tabs": ["login", "main", "settings", "calibration", "reference"]
                        },
                        "NONE": {
                            "level": 0,
                            "permissions": [],
                            "tabs": ["login"]
                        }
                    }
                    role_permissions = default_permissions.get(role_name, {
                        "level": 0,
                        "permissions": [],
                        "tabs": []
                    })
                
                roles.append(RoleInfo(
                    name=role_name,
                    level=role_permissions.get('level', role_manager.get_role_level(role_name)),
                    permissions=role_permissions.get('permissions', []),
                    tabs=role_permissions.get('tabs', [])
                ))
            except Exception as e:
                # Fallback: use minimal info if there's an error
                import logging
                logger = logging.getLogger('auth')
                logger.warning(f"Error getting permissions for role {role_name}: {e}")
                roles.append(RoleInfo(
                    name=role_name,
                    level=role_manager.get_role_level(role_name),
                    permissions=[],
                    tabs=[]
                ))
        
        return RolesResponse(
            status="success",
            roles=roles
        )
        
    except Exception as e:
        import logging
        logger = logging.getLogger('auth')
        logger.error(f"Error getting roles: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error getting roles: {str(e)}"
        )


# Token refresh endpoint removed - no longer using tokens


# Clear sessions endpoint removed - no longer using tokens

