"""Phase 3: Industrial exchange listing service.

Handles supply and demand listing creation, lifecycle transitions, validation
before publication, privacy filtering and audit recording.

No CIRCUIT certification of materials is claimed or implied.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import (
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from app.models.listing import (
    DemandListing,
    ListingStatus,
    SupplyListing,
    is_allowed_transition,
    transition_action,
)
from app.models.material_concept import MaterialConcept
from app.models.material_profile import MaterialProfile
from app.modules.knowledge_graph.models.facility import Facility
from app.repositories.listing_repository import (
    DemandListingRepository,
    SupplyListingRepository,
)
from app.schemas.listing import (
    DemandListingCreate,
    DemandListingPublic,
    DemandListingRestricted,
    DemandListingUpdate,
    SupplyListingCreate,
    SupplyListingPublic,
    SupplyListingRestricted,
    SupplyListingUpdate,
)
from app.services.audit_service import record_audit_event


class SupplyListingService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._listings = SupplyListingRepository(session)

    # -- read (public) --

    def list_public(
        self,
        *,
        material_concept_id: UUID | None = None,
        status: str | None = None,
        location: str | None = None,
        availability_date_from: date | None = None,
        availability_date_to: date | None = None,
        min_quantity: Decimal | None = None,
        max_quantity: Decimal | None = None,
        quantity_unit: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[SupplyListing], int]:
        return self._listings.list_public(
            material_concept_id=material_concept_id,
            status=status,
            location=location,
            availability_date_from=availability_date_from,
            availability_date_to=availability_date_to,
            min_quantity=min_quantity,
            max_quantity=max_quantity,
            quantity_unit=quantity_unit,
            page=page,
            page_size=page_size,
        )

    # -- read (own organisation) --

    def get_for_organisation(
        self,
        actor_organisation_id: UUID,
        listing_id: UUID,
    ) -> SupplyListing:
        listing = self._listings.get_by_id(listing_id)
        if listing is None:
            raise NotFoundError("listing_not_found", "Supply listing not found.")
        if listing.organisation_id != actor_organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only view supply listings for your own organisation.",
            )
        return listing

    def list_for_organisation(
        self,
        actor_organisation_id: UUID,
        *,
        material_concept_id: UUID | None = None,
        status: str | None = None,
        location: str | None = None,
        availability_date_from: date | None = None,
        availability_date_to: date | None = None,
        min_quantity: Decimal | None = None,
        max_quantity: Decimal | None = None,
        quantity_unit: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[SupplyListing], int]:
        return self._listings.list_for_organisation(
            organisation_id=actor_organisation_id,
            material_concept_id=material_concept_id,
            status=status,
            location=location,
            availability_date_from=availability_date_from,
            availability_date_to=availability_date_to,
            min_quantity=min_quantity,
            max_quantity=max_quantity,
            quantity_unit=quantity_unit,
            page=page,
            page_size=page_size,
        )

    # -- validation before publication (Module E) --

    def _validate_publication_prerequisites(
        self,
        actor_organisation_id: UUID,
        facility: Facility,
        material_profile: MaterialProfile,
        material_concept: MaterialConcept,
        suitability_assessment_id: UUID | None,
    ) -> None:
        """Validate all prerequisites before a listing can be published.

        Does not claim CIRCUIT certification of the material.
        """
        # Organisation verification
        from app.models.organisation import Organisation

        organisation = self._session.get(Organisation, actor_organisation_id)
        if organisation is None:
            raise NotFoundError("organisation_not_found", "Organisation not found.")
        if not organisation.is_verified:
            raise ValidationError(
                "organisation_not_verified",
                "Organisation must be verified before publishing a listing.",
            )

        # Facility verification
        if not facility.is_verified:
            raise ValidationError(
                "facility_not_verified",
                "Facility must be verified before publishing a listing.",
            )
        if facility.status != "ACTIVE":
            raise ValidationError(
                "facility_not_active",
                "Facility must be active before publishing a listing.",
            )

        # Material profile existence and scope
        if material_profile.profile_status != "ACTIVE":
            raise ValidationError(
                "material_profile_not_active",
                "Material profile must be active.",
            )
        if str(material_profile.material_concept_id) != str(material_concept.id):
            raise ValidationError(
                "material_profile_concept_mismatch",
                "Material profile does not reference the specified material concept.",
            )

        # Suitability assessment availability
        if suitability_assessment_id is not None:
            from app.models.industrial_application import MaterialApplicationSuitability

            assessment = self._session.get(
                MaterialApplicationSuitability, suitability_assessment_id
            )
            if assessment is None:
                raise NotFoundError(
                    "assessment_not_found", "Suitability assessment not found."
                )
            if str(assessment.material_profile_id) != str(material_profile.id):
                raise ValidationError(
                    "assessment_profile_mismatch",
                    "Suitability assessment does not reference the specified material profile.",
                )

    # -- create --

    def create_supply_listing(
        self,
        actor_organisation_id: UUID,
        payload: SupplyListingCreate,
    ) -> SupplyListing:
        # Load and validate referenced entities
        facility = self._session.get(Facility, payload.facility_id)
        if facility is None:
            raise NotFoundError("facility_not_found", "Facility not found.")
        if facility.organisation_id != actor_organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only create listings for facilities in your own organisation.",
            )

        material_profile = self._session.get(
            MaterialProfile, payload.material_profile_id
        )
        if material_profile is None:
            raise NotFoundError(
                "material_profile_not_found", "Material profile not found."
            )

        material_concept = self._session.get(
            MaterialConcept, payload.material_concept_id
        )
        if material_concept is None:
            raise NotFoundError(
                "material_concept_not_found", "Material concept not found."
            )

        listing = SupplyListing(
            organisation_id=actor_organisation_id,
            facility_id=payload.facility_id,
            material_profile_id=payload.material_profile_id,
            material_concept_id=payload.material_concept_id,
            suitability_assessment_id=payload.suitability_assessment_id,
            available_quantity=payload.available_quantity,
            quantity_unit=payload.quantity_unit.value,
            minimum_order_quantity=payload.minimum_order_quantity,
            supply_frequency=payload.supply_frequency.value,
            physical_form=payload.physical_form.value,
            packaging=payload.packaging,
            availability_date=payload.availability_date,
            expected_recurring_availability=payload.expected_recurring_availability,
            location=payload.location,
            pricing_type=payload.pricing_type.value,
            asking_price=payload.asking_price,
            price_basis=payload.price_basis.value,
            currency=payload.currency,
            listing_description=payload.listing_description,
            supporting_evidence=(
                {
                    "evidence_access_grant_ids": [
                        str(e) for e in payload.supporting_evidence
                    ]
                }
                if payload.supporting_evidence
                else None
            ),
            expiry_date=payload.expiry_date,
            status=ListingStatus.DRAFT.value,
            # Module H: allocation / auction references
            auction_reference=payload.auction_reference,
            allocation_reference=payload.allocation_reference,
            allocation_authority=payload.allocation_authority,
            allocation_date=payload.allocation_date,
            allocation_quantity=payload.allocation_quantity,
            allocation_outcome=payload.allocation_outcome,
            allocation_documentation=payload.allocation_documentation,
        )
        self._listings.add(listing)

        record_audit_event(
            self._session,
            organisation_id=actor_organisation_id,
            actor_user_id=None,  # set by caller if available
            action="listing.created",
            entity_type="supply_listing",
            entity_id=listing.id,
            metadata={
                "facility_id": str(payload.facility_id),
                "material_profile_id": str(payload.material_profile_id),
                "material_concept_id": str(payload.material_concept_id),
                "available_quantity": str(payload.available_quantity),
                "quantity_unit": payload.quantity_unit.value,
            },
        )
        self._session.commit()
        self._session.refresh(listing)
        return listing

    # -- update --

    def update_supply_listing(
        self,
        actor_organisation_id: UUID,
        listing_id: UUID,
        payload: SupplyListingUpdate,
    ) -> SupplyListing:
        listing = self.get_for_organisation(actor_organisation_id, listing_id)

        if listing.status not in (
            ListingStatus.DRAFT.value,
            ListingStatus.REJECTED.value,
        ):
            raise ValidationError(
                "listing_not_editable",
                "Only DRAFT or REJECTED listings can be updated.",
            )

        changes: dict[str, object] = {}
        update_fields = [
            "facility_id",
            "material_profile_id",
            "material_concept_id",
            "suitability_assessment_id",
            "available_quantity",
            "quantity_unit",
            "minimum_order_quantity",
            "supply_frequency",
            "physical_form",
            "packaging",
            "availability_date",
            "expected_recurring_availability",
            "location",
            "pricing_type",
            "asking_price",
            "price_basis",
            "currency",
            "listing_description",
            "supporting_evidence",
            "expiry_date",
            "auction_reference",
            "allocation_reference",
            "allocation_authority",
            "allocation_date",
            "allocation_quantity",
            "allocation_outcome",
            "allocation_documentation",
        ]
        for field in update_fields:
            new_value = getattr(payload, field, None)
            if new_value is not None:
                old_value = getattr(listing, field)
                if field in (
                    "quantity_unit",
                    "supply_frequency",
                    "physical_form",
                    "pricing_type",
                    "price_basis",
                ):
                    new_value = new_value.value
                if str(old_value) != str(new_value):
                    setattr(listing, field, new_value)
                    changes[field] = str(new_value)

        if not changes:
            return listing

        self._listings.save(listing)
        record_audit_event(
            self._session,
            organisation_id=actor_organisation_id,
            actor_user_id=None,
            action="listing.updated",
            entity_type="supply_listing",
            entity_id=listing_id,
            metadata=changes,
        )
        self._session.commit()
        self._session.refresh(listing)
        return listing

    # -- lifecycle transitions (Module D) --

    def submit_for_review(
        self,
        actor_organisation_id: UUID,
        listing_id: UUID,
        actor_user_id: UUID | None = None,
    ) -> SupplyListing:
        listing = self.get_for_organisation(actor_organisation_id, listing_id)
        from_status = ListingStatus(listing.status)
        to_status = ListingStatus.PENDING_REVIEW

        if not is_allowed_transition(from_status, to_status):
            raise ValidationError(
                "invalid_transition",
                f"Cannot move listing from {from_status.value} to {to_status.value}.",
            )

        # Run full publication validation before accepting into review
        facility = self._session.get(Facility, listing.facility_id)
        material_profile = self._session.get(
            MaterialProfile, listing.material_profile_id
        )
        material_concept = self._session.get(
            MaterialConcept, listing.material_concept_id
        )
        self._validate_publication_prerequisites(
            actor_organisation_id,
            facility,
            material_profile,
            material_concept,
            listing.suitability_assessment_id,
        )

        listing.status = to_status.value
        self._listings.save(listing)
        record_audit_event(
            self._session,
            organisation_id=actor_organisation_id,
            actor_user_id=actor_user_id,
            action=transition_action(from_status, to_status),
            entity_type="supply_listing",
            entity_id=listing_id,
            metadata={
                "from_status": from_status.value,
                "to_status": to_status.value,
            },
        )
        self._session.commit()
        self._session.refresh(listing)
        return listing

    def publish(
        self,
        actor_organisation_id: UUID,
        listing_id: UUID,
        actor_user_id: UUID | None = None,
    ) -> SupplyListing:
        listing = self.get_for_organisation(actor_organisation_id, listing_id)
        from_status = ListingStatus(listing.status)
        to_status = ListingStatus.PUBLISHED

        if not is_allowed_transition(from_status, to_status):
            raise ValidationError(
                "invalid_transition",
                f"Cannot move listing from {from_status.value} to {to_status.value}.",
            )

        listing.status = to_status.value
        listing.published_at = datetime.now(UTC)
        self._listings.save(listing)
        record_audit_event(
            self._session,
            organisation_id=actor_organisation_id,
            actor_user_id=actor_user_id,
            action=transition_action(from_status, to_status),
            entity_type="supply_listing",
            entity_id=listing_id,
            metadata={
                "from_status": from_status.value,
                "to_status": to_status.value,
                "published_at": listing.published_at.isoformat(),
            },
        )
        self._session.commit()
        self._session.refresh(listing)
        return listing

    def pause(
        self,
        actor_organisation_id: UUID,
        listing_id: UUID,
        reason: str | None = None,
        actor_user_id: UUID | None = None,
    ) -> SupplyListing:
        listing = self.get_for_organisation(actor_organisation_id, listing_id)
        from_status = ListingStatus(listing.status)
        to_status = ListingStatus.PAUSED

        if not is_allowed_transition(from_status, to_status):
            raise ValidationError(
                "invalid_transition",
                f"Cannot move listing from {from_status.value} to {to_status.value}.",
            )

        listing.status = to_status.value
        listing.paused_at = datetime.now(UTC)
        self._listings.save(listing)
        record_audit_event(
            self._session,
            organisation_id=actor_organisation_id,
            actor_user_id=actor_user_id,
            action=transition_action(from_status, to_status),
            entity_type="supply_listing",
            entity_id=listing_id,
            metadata={
                "from_status": from_status.value,
                "to_status": to_status.value,
                "reason": reason,
            },
        )
        self._session.commit()
        self._session.refresh(listing)
        return listing

    def resume(
        self,
        actor_organisation_id: UUID,
        listing_id: UUID,
        actor_user_id: UUID | None = None,
    ) -> SupplyListing:
        listing = self.get_for_organisation(actor_organisation_id, listing_id)
        from_status = ListingStatus(listing.status)
        to_status = ListingStatus.PUBLISHED

        if not is_allowed_transition(from_status, to_status):
            raise ValidationError(
                "invalid_transition",
                f"Cannot move listing from {from_status.value} to {to_status.value}.",
            )

        listing.status = to_status.value
        listing.paused_at = None
        self._listings.save(listing)
        record_audit_event(
            self._session,
            organisation_id=actor_organisation_id,
            actor_user_id=actor_user_id,
            action=transition_action(from_status, to_status),
            entity_type="supply_listing",
            entity_id=listing_id,
            metadata={
                "from_status": from_status.value,
                "to_status": to_status.value,
            },
        )
        self._session.commit()
        self._session.refresh(listing)
        return listing

    def close(
        self,
        actor_organisation_id: UUID,
        listing_id: UUID,
        reason: str | None = None,
        actor_user_id: UUID | None = None,
    ) -> SupplyListing:
        listing = self.get_for_organisation(actor_organisation_id, listing_id)
        from_status = ListingStatus(listing.status)
        to_status = ListingStatus.CLOSED

        if not is_allowed_transition(from_status, to_status):
            raise ValidationError(
                "invalid_transition",
                f"Cannot move listing from {from_status.value} to {to_status.value}.",
            )

        listing.status = to_status.value
        listing.closed_at = datetime.now(UTC)
        self._listings.save(listing)
        record_audit_event(
            self._session,
            organisation_id=actor_organisation_id,
            actor_user_id=actor_user_id,
            action=transition_action(from_status, to_status),
            entity_type="supply_listing",
            entity_id=listing_id,
            metadata={
                "from_status": from_status.value,
                "to_status": to_status.value,
                "reason": reason,
            },
        )
        self._session.commit()
        self._session.refresh(listing)
        return listing

    def reject(
        self,
        actor_organisation_id: UUID,
        listing_id: UUID,
        rejection_reason: str,
        actor_user_id: UUID | None = None,
    ) -> SupplyListing:
        listing = self.get_for_organisation(actor_organisation_id, listing_id)
        from_status = ListingStatus(listing.status)
        to_status = ListingStatus.REJECTED

        if from_status != ListingStatus.PENDING_REVIEW:
            raise ValidationError(
                "invalid_transition",
                "Only PENDING_REVIEW listings can be rejected.",
            )

        listing.status = to_status.value
        listing.rejected_at = datetime.now(UTC)
        listing.rejection_reason = rejection_reason
        self._listings.save(listing)
        record_audit_event(
            self._session,
            organisation_id=actor_organisation_id,
            actor_user_id=actor_user_id,
            action=transition_action(from_status, to_status),
            entity_type="supply_listing",
            entity_id=listing_id,
            metadata={
                "from_status": from_status.value,
                "to_status": to_status.value,
                "rejection_reason": rejection_reason,
            },
        )
        self._session.commit()
        self._session.refresh(listing)
        return listing

    def resubmit(
        self,
        actor_organisation_id: UUID,
        listing_id: UUID,
        actor_user_id: UUID | None = None,
    ) -> SupplyListing:
        listing = self.get_for_organisation(actor_organisation_id, listing_id)
        from_status = ListingStatus(listing.status)
        to_status = ListingStatus.DRAFT

        if not is_allowed_transition(from_status, to_status):
            raise ValidationError(
                "invalid_transition",
                f"Cannot move listing from {from_status.value} to {to_status.value}.",
            )

        listing.status = to_status.value
        listing.rejected_at = None
        listing.rejection_reason = None
        self._listings.save(listing)
        record_audit_event(
            self._session,
            organisation_id=actor_organisation_id,
            actor_user_id=actor_user_id,
            action=transition_action(from_status, to_status),
            entity_type="supply_listing",
            entity_id=listing_id,
            metadata={
                "from_status": from_status.value,
                "to_status": to_status.value,
            },
        )
        self._session.commit()
        self._session.refresh(listing)
        return listing

    def expire_listing(
        self,
        listing_id: UUID,
        actor_user_id: UUID | None = None,
    ) -> SupplyListing:
        """Mark a PUBLISHED listing as EXPIRED when its expiry_date passes."""
        listing = self._listings.get_by_id(listing_id)
        if listing is None:
            raise NotFoundError("listing_not_found", "Supply listing not found.")
        from_status = ListingStatus(listing.status)
        to_status = ListingStatus.EXPIRED
        if not is_allowed_transition(from_status, to_status):
            return listing  # Already terminal or not publishable

        listing.status = to_status.value
        self._listings.save(listing)
        record_audit_event(
            self._session,
            organisation_id=listing.organisation_id,
            actor_user_id=actor_user_id,
            action=transition_action(from_status, to_status),
            entity_type="supply_listing",
            entity_id=listing_id,
            metadata={
                "from_status": from_status.value,
                "to_status": to_status.value,
                "expiry_date": listing.expiry_date.isoformat()
                if listing.expiry_date
                else None,
            },
        )
        self._session.commit()
        self._session.refresh(listing)
        return listing

    # -- privacy: public vs restricted (Module F) --

    def to_public(self, listing: SupplyListing) -> SupplyListingPublic:
        return SupplyListingPublic.model_validate(listing)

    def to_restricted(self, listing: SupplyListing) -> SupplyListingRestricted:
        return SupplyListingRestricted.model_validate(listing)


class DemandListingService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._listings = DemandListingRepository(session)

    # -- read (public) --

    def list_public(
        self,
        *,
        material_concept_id: UUID | None = None,
        status: str | None = None,
        location: str | None = None,
        target_delivery_date_from: date | None = None,
        target_delivery_date_to: date | None = None,
        min_quantity: Decimal | None = None,
        max_quantity: Decimal | None = None,
        quantity_unit: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[DemandListing], int]:
        return self._listings.list_public(
            material_concept_id=material_concept_id,
            status=status,
            location=location,
            target_delivery_date_from=target_delivery_date_from,
            target_delivery_date_to=target_delivery_date_to,
            min_quantity=min_quantity,
            max_quantity=max_quantity,
            quantity_unit=quantity_unit,
            page=page,
            page_size=page_size,
        )

    # -- read (own organisation) --

    def get_for_organisation(
        self,
        actor_organisation_id: UUID,
        listing_id: UUID,
    ) -> DemandListing:
        listing = self._listings.get_by_id(listing_id)
        if listing is None:
            raise NotFoundError("listing_not_found", "Demand listing not found.")
        if listing.organisation_id != actor_organisation_id:
            raise ForbiddenError(
                "insufficient_permissions",
                "You can only view demand listings for your own organisation.",
            )
        return listing

    def list_for_organisation(
        self,
        actor_organisation_id: UUID,
        *,
        material_concept_id: UUID | None = None,
        status: str | None = None,
        location: str | None = None,
        target_delivery_date_from: date | None = None,
        target_delivery_date_to: date | None = None,
        min_quantity: Decimal | None = None,
        max_quantity: Decimal | None = None,
        quantity_unit: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[DemandListing], int]:
        return self._listings.list_for_organisation(
            organisation_id=actor_organisation_id,
            material_concept_id=material_concept_id,
            status=status,
            location=location,
            target_delivery_date_from=target_delivery_date_from,
            target_delivery_date_to=target_delivery_date_to,
            min_quantity=min_quantity,
            max_quantity=max_quantity,
            quantity_unit=quantity_unit,
            page=page,
            page_size=page_size,
        )

    # -- create --

    def create_demand_listing(
        self,
        actor_organisation_id: UUID,
        payload: DemandListingCreate,
    ) -> DemandListing:
        material_concept = self._session.get(
            MaterialConcept, payload.material_concept_id
        )
        if material_concept is None:
            raise NotFoundError(
                "material_concept_not_found", "Material concept not found."
            )

        if payload.intended_application_id is not None:
            from app.models.industrial_application import IndustrialApplication

            application = self._session.get(
                IndustrialApplication, payload.intended_application_id
            )
            if application is None:
                raise NotFoundError(
                    "application_not_found", "Intended application not found."
                )

        if payload.delivery_location_id is not None:
            from app.models.matching import DeliveryLocation

            delivery_location = self._session.get(
                DeliveryLocation, payload.delivery_location_id
            )
            if (
                delivery_location is None
                or delivery_location.organisation_id != actor_organisation_id
            ):
                raise ForbiddenError(
                    "insufficient_permissions",
                    "Delivery location must belong to your organisation.",
                )

        listing = DemandListing(
            organisation_id=actor_organisation_id,
            intended_application_id=payload.intended_application_id,
            material_concept_id=payload.material_concept_id,
            required_quantity=payload.required_quantity,
            minimum_quantity=payload.minimum_quantity,
            maximum_quantity=payload.maximum_quantity,
            quantity_unit=payload.quantity_unit.value,
            required_material_properties=payload.required_material_properties,
            delivery_location=payload.delivery_location,
            delivery_location_id=payload.delivery_location_id,
            target_delivery_date=payload.target_delivery_date,
            delivery_frequency=payload.delivery_frequency.value,
            target_price=payload.target_price,
            currency=payload.currency,
            required_permits_or_compliance=(
                payload.required_permits_or_compliance
                if payload.required_permits_or_compliance
                else None
            ),
            supporting_specifications=payload.supporting_specifications,
            listing_description=payload.listing_description,
            expiry_date=payload.expiry_date,
            status=ListingStatus.DRAFT.value,
        )
        self._listings.add(listing)

        record_audit_event(
            self._session,
            organisation_id=actor_organisation_id,
            actor_user_id=None,
            action="listing.created",
            entity_type="demand_listing",
            entity_id=listing.id,
            metadata={
                "material_concept_id": str(payload.material_concept_id),
                "required_quantity": str(payload.required_quantity),
                "quantity_unit": payload.quantity_unit.value,
            },
        )
        self._session.commit()
        self._session.refresh(listing)
        return listing

    # -- update --

    def update_demand_listing(
        self,
        actor_organisation_id: UUID,
        listing_id: UUID,
        payload: DemandListingUpdate,
    ) -> DemandListing:
        listing = self.get_for_organisation(actor_organisation_id, listing_id)

        if listing.status not in (
            ListingStatus.DRAFT.value,
            ListingStatus.REJECTED.value,
        ):
            raise ValidationError(
                "listing_not_editable",
                "Only DRAFT or REJECTED listings can be updated.",
            )

        changes: dict[str, object] = {}
        update_fields = [
            "intended_application_id",
            "material_concept_id",
            "required_quantity",
            "minimum_quantity",
            "maximum_quantity",
            "quantity_unit",
            "required_material_properties",
            "delivery_location",
            "delivery_location_id",
            "target_delivery_date",
            "delivery_frequency",
            "target_price",
            "currency",
            "required_permits_or_compliance",
            "supporting_specifications",
            "listing_description",
            "expiry_date",
        ]
        for field in update_fields:
            new_value = getattr(payload, field, None)
            if new_value is not None:
                old_value = getattr(listing, field)
                if field == "quantity_unit":
                    new_value = new_value.value
                if field == "delivery_frequency":
                    new_value = new_value.value
                if str(old_value) != str(new_value):
                    setattr(listing, field, new_value)
                    changes[field] = str(new_value)

        if not changes:
            return listing

        self._listings.save(listing)
        record_audit_event(
            self._session,
            organisation_id=actor_organisation_id,
            actor_user_id=None,
            action="listing.updated",
            entity_type="demand_listing",
            entity_id=listing_id,
            metadata=changes,
        )
        self._session.commit()
        self._session.refresh(listing)
        return listing

    # -- lifecycle transitions --

    def submit_for_review(
        self,
        actor_organisation_id: UUID,
        listing_id: UUID,
        actor_user_id: UUID | None = None,
    ) -> DemandListing:
        listing = self.get_for_organisation(actor_organisation_id, listing_id)
        from_status = ListingStatus(listing.status)
        to_status = ListingStatus.PENDING_REVIEW

        if not is_allowed_transition(from_status, to_status):
            raise ValidationError(
                "invalid_transition",
                f"Cannot move listing from {from_status.value} to {to_status.value}.",
            )

        listing.status = to_status.value
        self._listings.save(listing)
        record_audit_event(
            self._session,
            organisation_id=actor_organisation_id,
            actor_user_id=actor_user_id,
            action=transition_action(from_status, to_status),
            entity_type="demand_listing",
            entity_id=listing_id,
            metadata={
                "from_status": from_status.value,
                "to_status": to_status.value,
            },
        )
        self._session.commit()
        self._session.refresh(listing)
        return listing

    def publish(
        self,
        actor_organisation_id: UUID,
        listing_id: UUID,
        actor_user_id: UUID | None = None,
    ) -> DemandListing:
        listing = self.get_for_organisation(actor_organisation_id, listing_id)
        from_status = ListingStatus(listing.status)
        to_status = ListingStatus.PUBLISHED

        if not is_allowed_transition(from_status, to_status):
            raise ValidationError(
                "invalid_transition",
                f"Cannot move listing from {from_status.value} to {to_status.value}.",
            )

        from datetime import UTC

        listing.status = to_status.value
        listing.published_at = datetime.now(UTC)
        self._listings.save(listing)
        record_audit_event(
            self._session,
            organisation_id=actor_organisation_id,
            actor_user_id=actor_user_id,
            action=transition_action(from_status, to_status),
            entity_type="demand_listing",
            entity_id=listing_id,
            metadata={
                "from_status": from_status.value,
                "to_status": to_status.value,
                "published_at": listing.published_at.isoformat(),
            },
        )
        self._session.commit()
        self._session.refresh(listing)
        return listing

    def pause(
        self,
        actor_organisation_id: UUID,
        listing_id: UUID,
        reason: str | None = None,
        actor_user_id: UUID | None = None,
    ) -> DemandListing:
        listing = self.get_for_organisation(actor_organisation_id, listing_id)
        from_status = ListingStatus(listing.status)
        to_status = ListingStatus.PAUSED

        if not is_allowed_transition(from_status, to_status):
            raise ValidationError(
                "invalid_transition",
                f"Cannot move listing from {from_status.value} to {to_status.value}.",
            )

        from datetime import UTC

        listing.status = to_status.value
        listing.paused_at = datetime.now(UTC)
        self._listings.save(listing)
        record_audit_event(
            self._session,
            organisation_id=actor_organisation_id,
            actor_user_id=actor_user_id,
            action=transition_action(from_status, to_status),
            entity_type="demand_listing",
            entity_id=listing_id,
            metadata={
                "from_status": from_status.value,
                "to_status": to_status.value,
                "reason": reason,
            },
        )
        self._session.commit()
        self._session.refresh(listing)
        return listing

    def resume(
        self,
        actor_organisation_id: UUID,
        listing_id: UUID,
        actor_user_id: UUID | None = None,
    ) -> DemandListing:
        listing = self.get_for_organisation(actor_organisation_id, listing_id)
        from_status = ListingStatus(listing.status)
        to_status = ListingStatus.PUBLISHED

        if not is_allowed_transition(from_status, to_status):
            raise ValidationError(
                "invalid_transition",
                f"Cannot move listing from {from_status.value} to {to_status.value}.",
            )

        listing.status = to_status.value
        listing.paused_at = None
        self._listings.save(listing)
        record_audit_event(
            self._session,
            organisation_id=actor_organisation_id,
            actor_user_id=actor_user_id,
            action=transition_action(from_status, to_status),
            entity_type="demand_listing",
            entity_id=listing_id,
            metadata={
                "from_status": from_status.value,
                "to_status": to_status.value,
            },
        )
        self._session.commit()
        self._session.refresh(listing)
        return listing

    def close(
        self,
        actor_organisation_id: UUID,
        listing_id: UUID,
        reason: str | None = None,
        actor_user_id: UUID | None = None,
    ) -> DemandListing:
        listing = self.get_for_organisation(actor_organisation_id, listing_id)
        from_status = ListingStatus(listing.status)
        to_status = ListingStatus.CLOSED

        if not is_allowed_transition(from_status, to_status):
            raise ValidationError(
                "invalid_transition",
                f"Cannot move listing from {from_status.value} to {to_status.value}.",
            )

        from datetime import UTC

        listing.status = to_status.value
        listing.closed_at = datetime.now(UTC)
        self._listings.save(listing)
        record_audit_event(
            self._session,
            organisation_id=actor_organisation_id,
            actor_user_id=actor_user_id,
            action=transition_action(from_status, to_status),
            entity_type="demand_listing",
            entity_id=listing_id,
            metadata={
                "from_status": from_status.value,
                "to_status": to_status.value,
                "reason": reason,
            },
        )
        self._session.commit()
        self._session.refresh(listing)
        return listing

    def reject(
        self,
        actor_organisation_id: UUID,
        listing_id: UUID,
        rejection_reason: str,
        actor_user_id: UUID | None = None,
    ) -> DemandListing:
        listing = self.get_for_organisation(actor_organisation_id, listing_id)
        from_status = ListingStatus(listing.status)
        to_status = ListingStatus.REJECTED

        if from_status != ListingStatus.PENDING_REVIEW:
            raise ValidationError(
                "invalid_transition",
                "Only PENDING_REVIEW listings can be rejected.",
            )

        from datetime import UTC

        listing.status = to_status.value
        listing.rejected_at = datetime.now(UTC)
        listing.rejection_reason = rejection_reason
        self._listings.save(listing)
        record_audit_event(
            self._session,
            organisation_id=actor_organisation_id,
            actor_user_id=actor_user_id,
            action=transition_action(from_status, to_status),
            entity_type="demand_listing",
            entity_id=listing_id,
            metadata={
                "from_status": from_status.value,
                "to_status": to_status.value,
                "rejection_reason": rejection_reason,
            },
        )
        self._session.commit()
        self._session.refresh(listing)
        return listing

    def resubmit(
        self,
        actor_organisation_id: UUID,
        listing_id: UUID,
        actor_user_id: UUID | None = None,
    ) -> DemandListing:
        listing = self.get_for_organisation(actor_organisation_id, listing_id)
        from_status = ListingStatus(listing.status)
        to_status = ListingStatus.DRAFT

        if not is_allowed_transition(from_status, to_status):
            raise ValidationError(
                "invalid_transition",
                f"Cannot move listing from {from_status.value} to {to_status.value}.",
            )

        listing.status = to_status.value
        listing.rejected_at = None
        listing.rejection_reason = None
        self._listings.save(listing)
        record_audit_event(
            self._session,
            organisation_id=actor_organisation_id,
            actor_user_id=actor_user_id,
            action=transition_action(from_status, to_status),
            entity_type="demand_listing",
            entity_id=listing_id,
            metadata={
                "from_status": from_status.value,
                "to_status": to_status.value,
            },
        )
        self._session.commit()
        self._session.refresh(listing)
        return listing

    def expire_listing(
        self,
        listing_id: UUID,
        actor_user_id: UUID | None = None,
    ) -> DemandListing:
        listing = self._listings.get_by_id(listing_id)
        if listing is None:
            raise NotFoundError("listing_not_found", "Demand listing not found.")
        from_status = ListingStatus(listing.status)
        to_status = ListingStatus.EXPIRED
        if not is_allowed_transition(from_status, to_status):
            return listing

        listing.status = to_status.value
        self._listings.save(listing)
        record_audit_event(
            self._session,
            organisation_id=listing.organisation_id,
            actor_user_id=actor_user_id,
            action=transition_action(from_status, to_status),
            entity_type="demand_listing",
            entity_id=listing_id,
            metadata={
                "from_status": from_status.value,
                "to_status": to_status.value,
                "expiry_date": listing.expiry_date.isoformat()
                if listing.expiry_date
                else None,
            },
        )
        self._session.commit()
        self._session.refresh(listing)
        return listing

    # -- privacy --

    def to_public(self, listing: DemandListing) -> DemandListingPublic:
        return DemandListingPublic.model_validate(listing)

    def to_restricted(self, listing: DemandListing) -> DemandListingRestricted:
        return DemandListingRestricted.model_validate(listing)


__all__ = [
    "DemandListingService",
    "SupplyListingService",
]
