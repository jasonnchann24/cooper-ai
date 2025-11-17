from typing import Type, Dict, Any, Annotated
from abc import ABC, abstractmethod
from uuid import UUID
from fastapi import Depends, HTTPException, status
from sqlmodel.ext.asyncio.session import AsyncSession

from fastapi_ddd.domains.authentication.dependencies import get_current_user
from fastapi_ddd.core.database import get_session
from fastapi_ddd.core.containers import resolve_with_session
from fastapi_ddd.core.application.services import CoreAuthorizationService


# ----- Base Permission interface -----
class Permission(ABC):
    """Base permission contract."""

    @abstractmethod
    def can(self, action: str, actor: Any, target: Any = None) -> bool:
        pass


# ----- Permission Registry -----
class PermissionRegistry:
    _registry: Dict[str, Type[Permission]] = {}

    @classmethod
    def register(cls, resource: str, permission_cls: Type[Permission]):
        cls._registry[resource] = permission_cls

    @classmethod
    def get(cls, resource: str) -> Permission:
        permission_cls = cls._registry.get(resource)
        if not permission_cls:
            raise ValueError(f"No permission registered for resource '{resource}'")
        return permission_cls()


# ----- FastAPI Dependencies for Route Protection -----


class AllowAny:
    """Allow any user, authenticated or not"""

    async def __call__(self):
        return True


class IsAuthenticated:
    """Require authenticated user"""

    async def __call__(
        self,
        token: Annotated[str, Depends(get_current_user)],
    ):
        """Validates token exists, actual user validation happens in get_current_user"""
        if not token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required",
            )
        return True


class HasRole:
    """Check if user has specific role"""

    def __init__(self, role_name: str):
        self.role_name = role_name

    async def __call__(
        self,
        current_user: Annotated[
            Any,
            Depends(get_current_user),
        ],
        session: Annotated[AsyncSession, Depends(get_session)],
    ):
        auth_service = resolve_with_session(CoreAuthorizationService, session)
        has_role = await auth_service.user_has_role(current_user.id, self.role_name)

        if not has_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{self.role_name}' required",
            )
        return True


class HasPermission:
    """Check if user has specific permission"""

    def __init__(self, resource: str, action: str):
        self.resource = resource
        self.action = action

    async def __call__(
        self,
        current_user: Annotated[
            Any,
            Depends(get_current_user),
        ],
        session: Annotated[AsyncSession, Depends(get_session)],
    ):
        auth_service = resolve_with_session(CoreAuthorizationService, session)
        has_perm = await auth_service.user_has_permission(
            current_user.id, self.resource, self.action
        )

        if not has_perm:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission '{self.resource}:{self.action}' required",
            )
        return True


class IsAdmin:
    """Check if user is admin"""

    async def __call__(
        self,
        current_user: Annotated[
            Any,
            Depends(get_current_user),
        ],
        session: Annotated[AsyncSession, Depends(get_session)],
    ):
        auth_service = resolve_with_session(CoreAuthorizationService, session)
        is_admin = await auth_service.user_is_admin(current_user.id)

        if not is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required"
            )
        return True


class IsOwnerOrAdmin:
    """Check if user is resource owner or admin"""

    def __init__(self, owner_id_param: str = "id"):
        """
        Args:
            owner_id_param: Name of the path parameter containing the resource owner ID
        """
        self.owner_id_param = owner_id_param

    async def __call__(
        self,
        current_user: Annotated[
            Any,
            Depends(get_current_user),
        ],
        session: Annotated[AsyncSession, Depends(get_session)],
        resource_owner_id: UUID = None,  # Will be injected from path
    ):
        if resource_owner_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Resource owner ID required",
            )

        auth_service = resolve_with_session(CoreAuthorizationService, session)
        can_modify = await auth_service.user_can_modify_resource(
            current_user.id, resource_owner_id
        )

        if not can_modify:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Owner or admin access required",
            )
        return True


class RequireResourceOwnerOrAdmin:
    """
    Dependency for resources that have an owner_id/user_id field (BlogPost, Comment, etc).
    Fetches the resource first to check ownership.

    Usage:
        permissions={
            "update": [Depends(RequireResourceOwnerOrAdmin(
                service_class=PostService,
                owner_field="user_id"  # or "author_id", "owner_id", etc
            ))],
        }

    The service must have a method to get the resource (get(id)).
    """

    def __init__(self, service_class: type, owner_field: str = "user_id"):
        """
        Args:
            service_class: The service class to fetch the resource (e.g., PostService)
            owner_field: Name of the field that contains the owner ID (default: "user_id")
        """
        self.service_class = service_class
        self.owner_field = owner_field

    async def __call__(
        self,
        id: UUID,  # Resource ID from path
        current_user: Annotated[
            Any,
            Depends(get_current_user),
        ],
        session: Annotated[AsyncSession, Depends(get_session)],
    ):
        """Check if user owns the resource or is admin"""

        # Get the resource to check ownership
        service = resolve_with_session(self.service_class, session)
        resource = await service.get(id)

        # Get owner ID from the resource
        owner_id = getattr(resource, self.owner_field, None)
        if owner_id is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Resource does not have '{self.owner_field}' field",
            )

        # Check if user is owner or admin
        auth_service = resolve_with_session(CoreAuthorizationService, session)
        can_modify = await auth_service.user_can_modify_resource(
            current_user.id, owner_id
        )

        if not can_modify:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only modify your own resources unless you're an admin",
            )
        return True
