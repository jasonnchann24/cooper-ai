from fastapi import HTTPException, status
from fastapi_ddd.domains.authentication.schemas import UserCreateSchema, UserReadSchema
from fastapi_ddd.domains.authentication.services import UserService
from fastapi_ddd.domains.authorization.services import RoleService


class CoreUserRegistrationService:
    def __init__(self, user_service: UserService, role_service: RoleService):
        self.user_service = user_service
        self.role_service = role_service

    async def register_user_with_default_role(
        self, user_data: UserCreateSchema, default_role: str = "user"
    ) -> UserReadSchema:
        """
        Create user and assign default role in single transaction.

        Usage:
            app_service = resolve_with_session(CoreUserRegistrationService, session)
            user = await app_service.register_user_with_default_role(user_data)
            await session.commit()
        """
        user = await self.user_service.create(user_data)

        roles = await self.role_service.repository.get_by_names([default_role])

        if not roles:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Default role '{default_role}' not found",
            )

        await self.role_service.sync_user_to_roles(
            user_id=user.id, role_ids=[r.id for r in roles]
        )

        return UserReadSchema.model_validate(user)
