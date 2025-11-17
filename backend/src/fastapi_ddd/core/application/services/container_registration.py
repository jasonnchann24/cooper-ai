import punq
from .user_registration_service import CoreUserRegistrationService
from .authorization_service import CoreAuthorizationService


def register_application_services(container: punq.Container) -> None:
    """Register orchestration services"""
    container.register(CoreUserRegistrationService)
    container.register(CoreAuthorizationService)
