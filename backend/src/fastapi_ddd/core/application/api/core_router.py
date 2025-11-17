from fastapi import APIRouter
from fastapi import status, Depends
from fastapi_ddd.core.application.services import CoreUserRegistrationService
from fastapi_ddd.core.containers import resolve_with_session
from fastapi_ddd.core.permissions import AllowAny
from fastapi_ddd.core.database import get_session
from sqlmodel.ext.asyncio.session import AsyncSession
from fastapi_ddd.domains.authentication.schemas import UserReadSchema, UserCreateSchema

core_router = APIRouter(prefix="/api", tags=["authentication"])


@core_router.post(
    "/register",
    response_model=UserReadSchema,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(AllowAny())],
)
async def register(
    user_in: UserCreateSchema, session: AsyncSession = Depends(get_session)
):
    """Register a new user (alias for POST /users)"""
    service = resolve_with_session(CoreUserRegistrationService, session)
    result = await service.register_user_with_default_role(user_in)
    await session.commit()
    return result
