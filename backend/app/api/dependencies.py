from typing import Annotated

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.db.tenant import set_actor_role, set_tenant_context
from app.models.user import User, UserRole
from app.services.auth_service import AuthService
from app.services.evidence_access_grant_service import EvidenceAccessGrantService
from app.services.fulfilment_service import (
    BuyerReceiptService,
    CustodyService,
    DisputeService,
    EnvironmentalImpactService,
    LoadService,
    OrderService,
    ShipmentService,
    TransporterService,
)
from app.services.invitation_service import InvitationService
from app.services.listing_service import DemandListingService, SupplyListingService
from app.services.membership_service import MembershipService
from app.services.mfa_service import MfaService, get_mfa_service
from app.services.organisation_service import OrganisationService
from app.services.permit_service import PermitService
from app.services.session_service import SessionService, get_session_service
from app.services.user_service import UserService
from app.services.verification_service import VerificationService

bearer_scheme = HTTPBearer(
    auto_error=False,
    bearerFormat="JWT",
    scheme_name="BearerAuth",
    description="Short-lived JWT access token issued by /api/v1/auth/login or /refresh.",
)

DbSession = Annotated[Session, Depends(get_db)]


def get_auth_service(session: DbSession) -> AuthService:
    return AuthService(session)


def get_user_service(session: DbSession) -> UserService:
    return UserService(session)


def get_organisation_service(session: DbSession) -> OrganisationService:
    return OrganisationService(session)


def get_membership_service(session: DbSession) -> MembershipService:
    return MembershipService(session)


def get_invitation_service(session: DbSession) -> InvitationService:
    return InvitationService(session)


def get_verification_service(session: DbSession) -> VerificationService:
    return VerificationService(session)


def get_permit_service(session: DbSession) -> PermitService:
    return PermitService(session)


def get_evidence_access_grant_service(session: DbSession) -> EvidenceAccessGrantService:
    return EvidenceAccessGrantService(session)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: DbSession,
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError(
            "authentication_required",
            "Authentication credentials were not provided.",
        )

    try:
        claims = decode_access_token(credentials.credentials)
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedError("token_expired", "Access token has expired.") from exc
    except (jwt.InvalidTokenError, ValueError) as exc:
        raise UnauthorizedError("invalid_token", "Access token is invalid.") from exc

    # Establish transaction-local tenant context BEFORE querying User so that
    # strict PostgreSQL Row-Level Security (FORCE RLS) scopes the lookup to
    # the JWT's authenticated organisation_id.
    set_tenant_context(session, claims.organisation_id)

    user = session.get(User, claims.user_id)
    if (
        user is None
        or not user.is_active
        or user.organisation_id != claims.organisation_id
    ):
        raise UnauthorizedError("invalid_token", "Access token is invalid.")

    organisation = user.organisation
    if organisation is None or not organisation.is_active:
        raise UnauthorizedError("invalid_token", "Access token is invalid.")

    # Establish the authoritative role from the database record (never from
    # client payload) for RLS policies that govern platform-operator actions.
    set_actor_role(session, user.role.value)

    return user


def require_roles(*allowed_roles: UserRole):
    def dependency(
        current_user: Annotated[User, Depends(get_current_user)],
    ) -> User:
        if current_user.role not in allowed_roles:
            raise ForbiddenError(
                "insufficient_permissions",
                "You do not have permission to perform this action.",
            )
        return current_user

    return dependency


CurrentUser = Annotated[User, Depends(get_current_user)]
AdminUser = Annotated[User, Depends(require_roles(UserRole.ADMIN))]
AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
UserServiceDep = Annotated[UserService, Depends(get_user_service)]
OrganisationServiceDep = Annotated[
    OrganisationService, Depends(get_organisation_service)
]
MembershipServiceDep = Annotated[MembershipService, Depends(get_membership_service)]
InvitationServiceDep = Annotated[InvitationService, Depends(get_invitation_service)]
VerificationServiceDep = Annotated[
    VerificationService, Depends(get_verification_service)
]
PermitServiceDep = Annotated[PermitService, Depends(get_permit_service)]
EvidenceAccessGrantServiceDep = Annotated[
    EvidenceAccessGrantService, Depends(get_evidence_access_grant_service)
]


def get_supply_listing_service(session: DbSession) -> SupplyListingService:
    return SupplyListingService(session)


def get_demand_listing_service(session: DbSession) -> DemandListingService:
    return DemandListingService(session)


SupplyListingServiceDep = Annotated[
    SupplyListingService, Depends(get_supply_listing_service)
]
DemandListingServiceDep = Annotated[
    DemandListingService, Depends(get_demand_listing_service)
]


def get_transporter_service(session: DbSession) -> TransporterService:
    return TransporterService(session)


def get_order_service(session: DbSession) -> OrderService:
    return OrderService(session)


def get_shipment_service(session: DbSession) -> ShipmentService:
    return ShipmentService(session)


def get_load_service(session: DbSession) -> LoadService:
    return LoadService(session)


def get_custody_service(session: DbSession) -> CustodyService:
    return CustodyService(session)


def get_buyer_receipt_service(session: DbSession) -> BuyerReceiptService:
    return BuyerReceiptService(session)


def get_dispute_service(session: DbSession) -> DisputeService:
    return DisputeService(session)


def get_environmental_impact_service(session: DbSession) -> EnvironmentalImpactService:
    return EnvironmentalImpactService(session)


TransporterServiceDep = Annotated[TransporterService, Depends(get_transporter_service)]
OrderServiceDep = Annotated[OrderService, Depends(get_order_service)]
ShipmentServiceDep = Annotated[ShipmentService, Depends(get_shipment_service)]
LoadServiceDep = Annotated[LoadService, Depends(get_load_service)]
CustodyServiceDep = Annotated[CustodyService, Depends(get_custody_service)]
BuyerReceiptServiceDep = Annotated[
    BuyerReceiptService, Depends(get_buyer_receipt_service)
]
DisputeServiceDep = Annotated[DisputeService, Depends(get_dispute_service)]
EnvironmentalImpactServiceDep = Annotated[
    EnvironmentalImpactService, Depends(get_environmental_impact_service)
]
MfaServiceDep = Annotated[MfaService, Depends(get_mfa_service)]
SessionServiceDep = Annotated[SessionService, Depends(get_session_service)]
