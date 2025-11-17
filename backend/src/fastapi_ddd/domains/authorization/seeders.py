from sqlmodel.ext.asyncio.session import AsyncSession
from .repositories import RoleRepository, PermissionRepository
from .models import Role, Permission
from .schemas import RoleCreateSchema, PermissionCreateSchema


class RoleSeeder:
    """
    Idempotent seeder for roles
    """

    DEFAULT_ROLES = [
        RoleCreateSchema(name="superadmin", description="Full system access"),
        RoleCreateSchema(name="admin", description="Admin system access"),
        RoleCreateSchema(name="user", description="Regular user system access"),
    ]

    def __init__(self, roles: list[RoleCreateSchema] | None = None):
        self.roles = roles or self.DEFAULT_ROLES

    async def seed(self, session: AsyncSession) -> list[Role]:
        repo = RoleRepository(session=session)
        created_or_found = []

        desired_names = {r.name for r in self.roles}
        existing = await repo.get_by_names(desired_names)
        existing_map = {role.name: role for role in existing}

        for r in self.roles:
            if r.name in existing_map:
                created_or_found.append(existing_map[r.name])
                continue

            new_role = RoleCreateSchema(
                name=r.name, description=r.description, is_active=r.is_active
            )
            created = await repo.create(new_role.model_dump())
            created_or_found.append(created)

        return created_or_found


class PermissionSeeder:
    """
    Idempotent seeder for permissions.
    Domains should define their permissions here.
    """

    INITIAL_PERMISSIONS = [
        # Authentication domain permissions
        ["user", "read", "View user details"],
        ["user", "update", "Update user details"],
        ["user", "delete", "Delete user"],
        ["user", "list", "List all users"],
        # Authorization domain permissions
        ["role", "read", "View role details"],
        ["role", "create", "Create new role"],
        ["role", "update", "Update role"],
        ["role", "delete", "Delete role"],
        ["permission", "read", "View permission details"],
        ["permission", "create", "Create new permission"],
    ]

    DEFAULT_PERMISSIONS = [
        PermissionCreateSchema(resource=i[0], action=i[1], description=i[2])
        for i in INITIAL_PERMISSIONS
    ]

    def __init__(self, permissions: list[PermissionCreateSchema] | None = None):
        self.permissions = permissions or self.DEFAULT_PERMISSIONS

    async def seed(self, session: AsyncSession) -> list[Permission]:
        repo = PermissionRepository(session=session)
        created_or_found = []

        for perm in self.permissions:
            # Check if permission exists
            existing = await repo.get_by(resource=perm.resource, action=perm.action)

            if existing:
                created_or_found.append(existing)
                continue

            # Create new permission
            created = await repo.create(perm.model_dump())
            created_or_found.append(created)

        return created_or_found
