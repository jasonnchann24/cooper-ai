from uuid import UUID
from fastapi_ddd.domains.authorization.services import AuthorizationService


class CoreAuthorizationService:
    """
    Core service that wraps authorization domain logic.
    Prevents cross-domain dependencies - domains use this instead of authorization domain directly.

    Usage:
        auth_service = resolve_with_session(CoreAuthorizationService, session)
        has_role = await auth_service.user_has_role(user_id, "admin")
    """

    def __init__(self, auth_service: AuthorizationService):
        self.auth_service = auth_service

    async def user_has_role(self, user_id: UUID, role_name: str) -> bool:
        """Check if user has specific role"""
        return await self.auth_service.user_has_role(user_id, role_name)

    async def user_has_permission(
        self, user_id: UUID, resource: str, action: str
    ) -> bool:
        """Check if user has specific permission through their roles"""
        return await self.auth_service.user_has_permission(user_id, resource, action)

    async def user_can_modify_resource(
        self, user_id: UUID, resource_owner_id: UUID
    ) -> bool:
        """Check if user can modify a resource (owner or admin)"""
        return await self.auth_service.user_can_modify_resource(
            user_id, resource_owner_id
        )

    async def user_is_admin(self, user_id: UUID) -> bool:
        """Check if user has admin role"""
        return await self.auth_service.user_is_admin(user_id)
