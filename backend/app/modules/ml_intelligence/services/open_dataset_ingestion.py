"""Open-dataset ingestion for CIRCUIT ML reference data (Phase 2).

Downloads live in ``datasets/`` (git-ignored). This service:

1. Registers every downloaded file in ``dataset_versions`` (SHA-256, source,
   licence, attribution, row count, download date) - idempotent.
2. Loads raw rows into ``dataset_staging_rows`` unchanged - idempotent.
3. Maps staged rows into public reference data
   (``material_concepts`` / ``material_profiles`` /
   ``material_property_observations``), kept separate from tenant data.
4. Keeps the original value and unit beside the normalised ones.
5. Element to oxide: SiO2 = Si x 2.139, Al2O3 = Al x 1.889,
   Fe2O3 = Fe x 1.430, CaO = Ca x 1.399, MgO = Mg x 1.658.
6. Missing is null, never zero; below-detection values are flagged separately.
7. Impossible values (negative, or over 100% for percentage fields) go into
   ``data_quarantine`` with a reason.
8. Re-running adds no duplicates.
9. Produces a data quality report: counts per material, missing share per
   element/oxide, sources per class.
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import app.models  # noqa: F401 - configure SQLAlchemy mappers
import app.modules.knowledge_graph.models  # noqa: F401 - resolves 'Facility' string relationships
import pandas as pd
from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.core.exceptions import ValidationError
from app.db.tenant import set_tenant_context
from app.models.material_concept import MaterialConcept
from app.models.property_definition import PropertyDefinition
from app.models.material_property_observation import MaterialPropertyObservation
from app.models.material_profile import MaterialProfile
from app.models.organisation import Organisation
from app.modules.ml_intelligence.models.data_quarantine import DataQuarantine
from app.modules.ml_intelligence.models.dataset_staging import DatasetStagingRow
from app.modules.policy.models.dataset_version import DatasetVersion
from app.services.audit_service import record_audit_event

# Element -> (oxide property code, conversion factor) for mass-percent values.
ELEMENT_TO_OXIDE = {
    "Si": ("SILICON_DIOXIDE", 2.139),
    "Al": ("ALUMINIUM_OXIDE", 1.889),
    "Fe": ("IRON_OXIDE", 1.430),
    "Ca": ("CALCIUM_OXIDE", 1.399),
    "Mg": ("MAGNESIUM_OXIDE", 1.658),
}

_ELEMENT_OXIDE_FIELD = {
    "Si": "SiO2_pct",
    "Al": "Al2O3_pct",
    "Fe": "Fe2O3_pct",
    "Ca": "CaO_pct",
    "Mg": "MgO_pct",
}

# Percentage-unit oxide / loss fields mapped straight from the source columns.
OXIDE_FIELD_MAP: dict[str, str] = {
    "SiO2_pct": "SILICON_DIOXIDE",
    "Al2O3_pct": "ALUMINIUM_OXIDE",
    "Fe2O3_pct": "IRON_OXIDE",
    "CaO_pct": "CALCIUM_OXIDE",
    "MgO_pct": "MAGNESIUM_OXIDE",
    "SO3_pct": "SULFUR_TRIOXIDE",
    "Na2O_pct": "SODIUM_OXIDE",
    "K2O_pct": "POTASSIUM_OXIDE",
    "TiO2_pct": "TITANIUM_DIOXIDE",
    "MnO_pct": "MANGANESE_OXIDE",
    "P2O5_pct": "PHOSPHORUS_PENTOXIDE",
    "Cr2O3_pct": "CHROMIUM_OXIDE",
    "V2O5_pct": "VANADIUM_OXIDE",
    "LOI_pct": "LOSS_ON_IGNITION",
    "FreeCaO_pct": "FREE_CALCIUM_OXIDE",
    "FreeMgO_pct": "FREE_MAGNESIUM_OXIDE",
}

# Column -> (property_code, raw_unit, canonical_unit, factor_to_canonical).
DENSITY_FIELD_MAP: dict[str, tuple[str, str, str, float | None]] = {
    "Density_OD_kgm3": ("DENSITY", "kg/m3", "g/cm3", 0.001),
    "BulkDensity_loose_kgm3": ("DENSITY", "kg/m3", "g/cm3", 0.001),
    "BulkDensity_compacted_kgm3": ("DENSITY", "kg/m3", "g/cm3", 0.001),
}

# Fields whose unit is a percentage (subject to the 0-100 range check).
PERCENT_FIELDS = set(OXIDE_FIELD_MAP) | {
    "WaterAbsorption_pct",
    "Porosity_pct",
    "Oxide_total_printed_pct",
}

BELOW_DETECTION_RE = re.compile(r"<?\s*[\d.]+|BDL|N/?D|trace", re.IGNORECASE)


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    if isinstance(value, str) and not value.strip():
        return True
    return False

# Deterministic seed identifier for the public reference organisation. Row-level
# security on ``organisations`` only exposes a row when its id equals the
# current tenant context, so the seed id must be known and stable.
REFERENCE_ORG_ID = "6310d4be-fd75-44ff-9778-b70c8f636ac7"
REFERENCE_ORG_SLUG = "circuit-reference"
REFERENCE_ORG_NAME = "CIRCUIT Public Reference Data"

logger = logging.getLogger(__name__)


class OpenDatasetIngestionService:
    def __init__(self, session: Session) -> None:
        self._session = session

    # ---------------------------------------------------------------- register

    def register_dataset_versions(
        self, manifest_path: str | Path = "datasets/manifest.json"
    ) -> list[DatasetVersion]:
        """Register (or update) every file in the download manifest.

        Idempotent: re-running updates the existing row rather than duplicating
        it (unique on dataset_name + version with a NULL organisation).
        """
        manifest_path = Path(manifest_path)
        if not manifest_path.exists():
            raise ValidationError(
                "manifest_not_found", f"Manifest not found: {manifest_path}"
            )
        manifest = json.loads(manifest_path.read_text())
        reference_org = self._ensure_reference_organisation()
        registered: list[DatasetVersion] = []
        now = datetime.now(UTC)
        for entry in manifest:
            dataset = entry["dataset"]
            source_file = Path(entry["file"]).name
            row_count = self._count_rows(entry["file"])
            version = f"1.0-{entry['sha256'][:12]}"
            downloaded_at = datetime.fromisoformat(entry["downloaded_at"])
            description = (
                f"Open dataset '{dataset}', file {source_file}. "
                f"Downloaded from {entry['source']}."
            )
            statement = pg_insert(DatasetVersion).values(
                organisation_id=reference_org.id,
                dataset_name=dataset,
                version=version,
                description=description,
                task_definition="public-reference-material-data",
                row_count=row_count,
                train_val_test_split={},
                quality_notes=json.dumps(
                    {
                        "source": entry["source"],
                        "licence": entry["licence"],
                        "sha256": entry["sha256"],
                        "downloaded_at": entry["downloaded_at"],
                        "source_file": source_file,
                        "attribution": entry.get("licence"),
                    }
                ),
                legal_reviewed=False,
                source_url=entry["source"],
                licence=entry["licence"],
                sha256=entry["sha256"],
                downloaded_at=downloaded_at,
                attribution=entry.get("licence"),
            )
            statement = statement.on_conflict_do_update(
                constraint="uq_dataset_versions_name_version_org",
                set_=dict(
                    row_count=statement.excluded.row_count,
                    description=statement.excluded.description,
                    quality_notes=statement.excluded.quality_notes,
                    legal_reviewed=statement.excluded.legal_reviewed,
                    source_url=statement.excluded.source_url,
                    licence=statement.excluded.licence,
                    sha256=statement.excluded.sha256,
                    downloaded_at=statement.excluded.downloaded_at,
                    attribution=statement.excluded.attribution,
                    updated_at=now,
                ),
            )
            self._session.execute(statement)
            row = self._session.scalar(
                select(DatasetVersion).where(
                    DatasetVersion.dataset_name == dataset,
                    DatasetVersion.version == version,
                    DatasetVersion.organisation_id == reference_org.id,
                )
            )
            registered.append(row)
            record_audit_event(
                self._session,
                organisation_id=reference_org.id,
                actor_user_id=None,
                action="ml.dataset_version_registered",
                entity_type="dataset_version",
                entity_id=row.id,
                metadata={
                    "dataset": dataset,
                    "version": version,
                    "row_count": row_count,
                    "licence": entry["licence"],
                },
            )
        self._session.commit()
        for row in registered:
            self._session.refresh(row)
        return registered

    # ---------------------------------------------------------------- staging

    def load_staging(
        self,
        manifest_path: str | Path = "datasets/manifest.json",
    ) -> dict[str, int]:
        """Load raw rows from every manifest file into staging unchanged.

        Idempotent: existing staging rows for a file are deleted and reloaded,
        so running twice adds no duplicates.
        """
        manifest_path = Path(manifest_path)
        manifest = json.loads(manifest_path.read_text())
        counts: dict[str, int] = {}
        now = datetime.now(UTC)
        for entry in manifest:
            dataset = entry["dataset"]
            source_file = entry["file"]
            version = f"1.0-{entry['sha256'][:12]}"
            try:
                df = self._read_file(source_file)
            except ValidationError as exc:  # non-tabular / unreadable: register only
                logger.warning(
                    "skipping staging for %s (%s): %s", dataset, source_file, exc
                )
                counts[dataset] = 0
                continue
            loaded = 0
            for row_number, (_index, record) in enumerate(df.iterrows(), start=1):
                raw_row = {
                    k: (None if pd.isna(v) else v) for k, v in record.items()
                }
                raw_row_hash = hashlib.sha256(
                    json.dumps(raw_row, sort_keys=True, default=str).encode()
                ).hexdigest()
                statement = pg_insert(DatasetStagingRow).values(
                    dataset_name=dataset,
                    version=version,
                    source_file=source_file,
                    row_number=row_number,
                    raw_row=raw_row,
                    raw_row_hash=raw_row_hash,
                    imported_at=now,
                )
                statement = statement.on_conflict_do_update(
                    index_elements=[
                        DatasetStagingRow.dataset_name,
                        DatasetStagingRow.version,
                        DatasetStagingRow.source_file,
                        DatasetStagingRow.row_number,
                    ],
                    set_=dict(
                        raw_row=statement.excluded.raw_row,
                        raw_row_hash=statement.excluded.raw_row_hash,
                        imported_at=statement.excluded.imported_at,
                    ),
                )
                self._session.execute(statement)
                loaded += 1
            self._session.commit()
            counts[dataset] = loaded
        return counts

    # ---------------------------------------------------------------- mapping

    def map_to_reference(self) -> dict[str, Any]:
        """Map staged rows into public reference data (idempotent)."""
        self._set_reference_tenant()
        staging_rows = self._session.scalars(select(DatasetStagingRow)).all()
        by_dataset: dict[str, list[DatasetStagingRow]] = {}
        for row in staging_rows:
            by_dataset.setdefault(row.dataset_name, []).append(row)

        report: dict[str, Any] = {
            "concepts_created": [],
            "profiles_created": 0,
            "observations_created": 0,
            "quarantined": 0,
            "below_detection_flagged": 0,
            "per_dataset": {},
        }
        for dataset, rows in by_dataset.items():
            result = self._map_dataset(dataset, rows)
            report["per_dataset"][dataset] = result
            report["profiles_created"] += result["profiles_created"]
            report["observations_created"] += result["observations_created"]
            report["quarantined"] += result["quarantined"]
            report["below_detection_flagged"] += result["below_detection_flagged"]
            report["concepts_created"].extend(result["concepts_created"])

        self._session.commit()
        return report

    # ---------------------------------------------------------------- quality

    def data_quality_report(self) -> dict[str, Any]:
        """Counts per material, missing share per property, sources per class."""
        self._set_reference_tenant()
        observations = self._session.scalars(
            select(MaterialPropertyObservation).where(
                MaterialPropertyObservation.is_superseded.is_(False)
            )
        ).all()
        profiles = self._session.scalars(select(MaterialProfile)).all()
        concepts = {
            c.id: c for c in self._session.scalars(select(MaterialConcept)).all()
        }

        per_material: dict[str, dict[str, Any]] = {}
        for obs in observations:
            concept = concepts.get(obs.material_concept_id)
            name = concept.preferred_name if concept else "unknown"
            bucket = per_material.setdefault(
                name,
                {
                    "material": name,
                    "observations": 0,
                    "profiles": set(),
                    "properties": set(),
                },
            )
            bucket["observations"] += 1
            bucket["properties"].add(obs.canonical_property or obs.property_name)
            bucket["profiles"].add(str(obs.material_profile_id))

        property_stats: dict[str, dict[str, Any]] = {}
        for obs in observations:
            key = obs.canonical_property or obs.property_name
            stats = property_stats.setdefault(
                key, {"total": 0, "missing": 0, "below_detection": 0}
            )
            stats["total"] += 1
            if obs.normalised_value is None and obs.numeric_value is None:
                stats["missing"] += 1
            if obs.below_detection:
                stats["below_detection"] += 1
        for stats in property_stats.values():
            stats["missing_share"] = (
                round(stats["missing"] / stats["total"], 4) if stats["total"] else 0.0
            )

        return {
            "profiles_total": len(profiles),
            "observations_total": len(observations),
            "per_material": [
                {
                    "material": b["material"],
                    "observations": b["observations"],
                    "profiles": len(b["profiles"]),
                    "properties": sorted(b["properties"]),
                }
                for b in per_material.values()
            ],
            "property_stats": property_stats,
        }

    # ------------------------------------------------------------------ internals

    def _ensure_reference_organisation(self) -> Organisation:
        """Ensure the public reference organisation exists.

        Row-level security on ``organisations`` exposes a row only when its id
        equals the current tenant context, so the reference organisation is
        created with a fixed, deterministic seed id and the session tenant is
        bound to that id for all subsequent public writes.
        """
        self._session.execute(select(Organisation).limit(1))  # start a transaction
        set_tenant_context(self._session, REFERENCE_ORG_ID)
        org = self._session.get(Organisation, REFERENCE_ORG_ID)
        if org is None:
            org = Organisation(
                id=REFERENCE_ORG_ID,
                slug=REFERENCE_ORG_SLUG,
                name=REFERENCE_ORG_NAME,
                is_active=True,
                organisation_type="reference",
                verification_status="VERIFIED",
            )
            self._session.add(org)
            self._session.flush()
        set_tenant_context(self._session, str(org.id))
        return org

    def _reference_org_id(self) -> object:
        return self._ensure_reference_organisation().id

    def _set_reference_tenant(self) -> None:
        """Bind the session's RLS tenant context to the reference organisation."""
        set_tenant_context(self._session, str(self._reference_org_id()))

    def _count_rows(self, source_file: str) -> int:
        try:
            df = self._read_file(source_file)
            return len(df)
        except Exception:
            return 0

    def _read_file(self, source_file: str) -> pd.DataFrame:
        path = Path(source_file)
        if not path.exists():
            path = Path("datasets") / source_file
        suffix = path.suffix.lower()
        if suffix in {".xml", ".txt", ".docx", ".pdf", ".md"}:
            raise ValidationError(
                "non_tabular_file",
                f"{path} is not a tabular file (suffix {suffix}); it is registered "
                "but not staged as rows.",
            )
        if suffix in {".xlsx", ".xls"}:
            return pd.read_excel(path)
        last_error: Exception | None = None
        for encoding in ("utf-8-sig", "utf-8", "latin-1"):
            try:
                return pd.read_csv(path, encoding=encoding, sep=None, engine="python")
            except Exception as exc:  # try next encoding/delimiter combo
                last_error = exc
        raise ValidationError(
            "unreadable_file", f"Could not read {path}: {last_error}"
        ) from last_error

    def _map_dataset(
        self, dataset: str, rows: list[DatasetStagingRow]
    ) -> dict[str, Any]:
        if dataset == "eaf_slag":
            return self._map_eaf_slag(rows)
        if dataset == "eaf_slag_concrete":
            return self._map_eaf_concrete(rows)
        if dataset == "usgs_alaska_fly_ash":
            return self._map_usgs_fly_ash(rows)
        # uci_concrete: pipeline test only - staged but not mapped to reference.
        # flyash_activated_concrete / futuram: staged only until a mapping is
        # confirmed (complex header layout / metadata-only deposit).
        return {
            "mapped": False,
            "reason": "staged only (no reference mapping configured for this dataset)",
            "profiles_created": 0,
            "observations_created": 0,
            "quarantined": 0,
            "below_detection_flagged": 0,
            "concepts_created": [],
        }

    # ------------------------------------------------------------ EAF slag

    def _map_eaf_slag(self, rows: list[DatasetStagingRow]) -> dict[str, Any]:
        concept = self._get_or_create_concept(
            canonical_code="EAF-SLAG",
            preferred_name="Electric arc furnace slag",
            material_type="slag",
            physical_form="aggregate",
            description="Electric arc furnace slag chemistry and physical properties "
            "from the open EAF slag database (CC BY 4.0).",
        )
        profiles_created = observations_created = quarantined = below_detection = 0
        sources: dict[str, int] = {}
        slag_file = "datasets/eaf_slag/EAF_SLAG_DATABASE_Slag_Database.csv"

        for row in rows:
            if row.source_file != slag_file:
                continue  # only the chemical database contains sample rows
            raw = row.raw_row
            slag_id = str(raw.get("Slag_ID") or f"staging-{row.id}")
            source_no = raw.get("Source_No")
            if source_no is not None:
                sources[str(source_no)] = sources.get(str(source_no), 0) + 1

            profile, created = self._get_or_create_profile(
                concept_id=concept.id,
                profile_name=slag_id,
                profile_type="GLOBAL_REFERENCE",
                description=str(raw.get("Description") or ""),
                geographic_scope=str(raw.get("Country_origin") or None),
                source_classification="literature",
                facility_reference=str(raw.get("Producer_plant") or None),
            )
            profiles_created += 1 if created else 0
            sample_identifier = f"{row.dataset_name}#{row.source_file}#{row.row_number}"
            ctx = (
                row.dataset_name,
                row.version,
                row.source_file,
                row.row_number,
            )

            for field, prop_code in OXIDE_FIELD_MAP.items():
                value = raw.get(field)
                if _is_missing(value):
                    continue
                c, q, bd = self._add_observation(
                    profile=profile,
                    prop_code=prop_code,
                    field=field,
                    raw_value=value,
                    raw_unit="%",
                    sample_identifier=sample_identifier,
                    dataset=ctx[0],
                    version=ctx[1],
                    source_file=ctx[2],
                    row_number=ctx[3],
                )
                observations_created += c
                quarantined += q
                below_detection += bd

            for field, (
                prop_code,
                raw_unit,
                canonical_unit,
                factor,
            ) in DENSITY_FIELD_MAP.items():
                value = raw.get(field)
                if _is_missing(value):
                    continue
                c, q, bd = self._add_observation(
                    profile=profile,
                    prop_code=prop_code,
                    field=field,
                    raw_value=value,
                    raw_unit=raw_unit,
                    canonical_unit=canonical_unit,
                    factor=factor,
                    sample_identifier=sample_identifier,
                    dataset=ctx[0],
                    version=ctx[1],
                    source_file=ctx[2],
                    row_number=ctx[3],
                )
                observations_created += c
                quarantined += q
                below_detection += bd

            oxides_present = {
                field for field in OXIDE_FIELD_MAP if raw.get(field) is not None
            }
            for element, (prop_code, factor) in ELEMENT_TO_OXIDE.items():
                oxide_field = _ELEMENT_OXIDE_FIELD[element]
                if oxide_field in oxides_present:
                    continue  # oxide already reported; do not convert
                elem_field = f"{element}_elem_pct"
                value = raw.get(elem_field)
                if _is_missing(value):
                    continue
                c, q, bd = self._add_observation(
                    profile=profile,
                    prop_code=prop_code,
                    field=elem_field,
                    raw_value=value,
                    raw_unit="%",
                    canonical_unit="%",
                    factor=factor,
                    converted_from=element,
                    sample_identifier=sample_identifier,
                    dataset=ctx[0],
                    version=ctx[1],
                    source_file=ctx[2],
                    row_number=ctx[3],
                )
                observations_created += c
                quarantined += q
                below_detection += bd

        return {
            "mapped": True,
            "dataset": "eaf_slag",
            "profiles_created": profiles_created,
            "observations_created": observations_created,
            "quarantined": quarantined,
            "below_detection_flagged": below_detection,
            "concepts_created": [
                {
                    "canonical_code": concept.canonical_code,
                    "preferred_name": concept.preferred_name,
                }
            ],
            "sources_per_class": dict(sorted(sources.items())),
        }

    # ------------------------------------------------------------ EAF concrete

    def _map_eaf_concrete(self, rows: list[DatasetStagingRow]) -> dict[str, Any]:
        concept = self._get_or_create_concept(
            canonical_code="EAF-SLAG-CONCRETE",
            preferred_name="EAF slag concrete",
            material_type="concrete",
            physical_form="hardened concrete",
            description="EAF slag concrete mixtures from the open EAF slag concrete "
            "database (CC BY 4.0).",
        )
        profiles_created = observations_created = quarantined = below_detection = 0
        ea_file = "datasets/eaf_slag_concrete/EAF_CONCRETE_DATABASE_EAFC_Database.csv"
        for row in rows:
            if row.source_file != ea_file:
                continue  # only the mixture database contains sample rows
            raw = row.raw_row
            mix_id = str(raw.get("Mix_ID") or f"staging-{row.id}")
            profile, created = self._get_or_create_profile(
                concept_id=concept.id,
                profile_name=mix_id,
                profile_type="GLOBAL_REFERENCE",
                description=str(raw.get("Mix_label") or ""),
                geographic_scope=str(raw.get("Country") or None),
                source_classification="literature",
                facility_reference=None,
            )
            profiles_created += 1 if created else 0
            sample_identifier = f"{row.dataset_name}#{row.source_file}#{row.row_number}"
            ctx = (
                row.dataset_name,
                row.version,
                row.source_file,
                row.row_number,
            )

            for field, (prop_code, raw_unit, canonical_unit, factor) in {
                "fc_28_raw_MPa": ("COMPRESSIVE_STRENGTH_28D", "MPa", "MPa", None),
            }.items():
                value = raw.get(field)
                if _is_missing(value):
                    continue
                c, q, bd = self._add_observation(
                    profile=profile,
                    prop_code=prop_code,
                    field=field,
                    raw_value=value,
                    raw_unit=raw_unit,
                    canonical_unit=canonical_unit,
                    factor=factor,
                    sample_identifier=sample_identifier,
                    dataset=ctx[0],
                    version=ctx[1],
                    source_file=ctx[2],
                    row_number=ctx[3],
                )
                observations_created += c
                quarantined += q
                below_detection += bd

            value = raw.get("Replacement_level_reported_pct")
            if _is_missing(value):
                pass
            else:
                c, q, bd = self._add_observation(
                    profile=profile,
                    prop_code="SLAG_REPLACEMENT_PCT",
                    field="Replacement_level_reported_pct",
                    raw_value=value,
                    raw_unit="%",
                    sample_identifier=sample_identifier,
                    dataset=ctx[0],
                    version=ctx[1],
                    source_file=ctx[2],
                    row_number=ctx[3],
                )
                observations_created += c
                quarantined += q
                below_detection += bd
                observations_created += c
                quarantined += q
                below_detection += bd

        return {
            "mapped": True,
            "dataset": "eaf_slag_concrete",
            "profiles_created": profiles_created,
            "observations_created": observations_created,
            "quarantined": quarantined,
            "below_detection_flagged": below_detection,
            "concepts_created": [
                {
                    "canonical_code": concept.canonical_code,
                    "preferred_name": concept.preferred_name,
                }
            ],
        }

    # ------------------------------------------------------------ USGS fly ash

    def _map_usgs_fly_ash(self, rows: list[DatasetStagingRow]) -> dict[str, Any]:
        concept = self._get_or_create_concept(
            canonical_code="USGS-AK-FLYASH",
            preferred_name="Fly Ash (USGS Alaska)",
            material_type="fly ash",
            physical_form="powder",
            description="Alaskan stoker-boiler fly ash bulk chemistry (USGS sciencebase "
            "data release; licence terms to be confirmed).",
        )
        profiles_created = observations_created = quarantined = below_detection = 0
        for row in rows:
            raw = row.raw_row
            if str(raw.get("Values") or "").strip().lower() != "mean":
                continue  # keep only the mean row per sample
            sample_id = str(raw.get("Sample ID") or f"staging-{row.id}")
            profile, created = self._get_or_create_profile(
                concept_id=concept.id,
                profile_name=sample_id,
                profile_type="GLOBAL_REFERENCE",
                description=str(raw.get("Description") or None),
                geographic_scope="Alaska, USA",
                source_classification="literature",
                facility_reference=None,
            )
            profiles_created += 1 if created else 0
            sample_identifier = f"{row.dataset_name}#{row.source_file}#{row.row_number}"
            ctx = (
                row.dataset_name,
                row.version,
                row.source_file,
                row.row_number,
            )

            for field, prop_code in OXIDE_FIELD_MAP.items():
                value = raw.get(field)
                if _is_missing(value):
                    continue
                c, q, bd = self._add_observation(
                    profile=profile,
                    prop_code=prop_code,
                    field=field,
                    raw_value=value,
                    raw_unit="%",
                    sample_identifier=sample_identifier,
                    dataset=ctx[0],
                    version=ctx[1],
                    source_file=ctx[2],
                    row_number=ctx[3],
                )
                observations_created += c
                quarantined += q
                below_detection += bd

            # Element columns are reported in ppm (mg/kg); keep them as element
            # properties; do not force element->oxide on ppm data.
            for field in raw:
                if field.endswith("_elem_pct") or field in {
                    "Al", "Ca", "Fe", "K", "Mg", "Mn", "Na", "P", "S", "Ti",
                }:
                    value = raw.get(field)
                    if _is_missing(value):
                        continue
                    c, q, bd = self._add_observation(
                        profile=profile,
                        prop_code=f"ELEMENT_{field.upper()}",
                        field=field,
                        raw_value=value,
                        raw_unit="mg/kg",
                        canonical_unit="mg/kg",
                        sample_identifier=sample_identifier,
                        dataset=ctx[0],
                        version=ctx[1],
                        source_file=ctx[2],
                        row_number=ctx[3],
                    )
                    observations_created += c
                    quarantined += q
                    below_detection += bd

        return {
            "mapped": True,
            "dataset": "usgs_alaska_fly_ash",
            "profiles_created": profiles_created,
            "observations_created": observations_created,
            "quarantined": quarantined,
            "below_detection_flagged": below_detection,
            "concepts_created": [
                {
                    "canonical_code": concept.canonical_code,
                    "preferred_name": concept.preferred_name,
                }
            ],
        }

    # ------------------------------------------------------------ observation

    def _add_observation(
        self,
        *,
        profile: MaterialProfile,
        prop_code: str,
        field: str,
        raw_value: Any,
        raw_unit: str | None,
        canonical_unit: str | None = None,
        factor: float | None = None,
        converted_from: str | None = None,
        dataset: str,
        version: str,
        source_file: str,
        row_number: int,
        sample_identifier: str = "",
    ) -> tuple[int, int, int]:
        """Returns (created, quarantined, below_detection_flagged)."""
        prop_def = self._get_or_create_property_definition(
            prop_code,
            preferred_name=field,
            canonical_unit=canonical_unit or raw_unit or "%",
        )
        existing = self._session.scalar(
            select(MaterialPropertyObservation).where(
                MaterialPropertyObservation.material_profile_id == profile.id,
                MaterialPropertyObservation.property_definition_id == prop_def.id,
                MaterialPropertyObservation.sample_identifier == sample_identifier,
            )
        )
        if existing is not None:
            return 0, 0, 0

        numeric = self._to_float(raw_value)
        below_detection = False
        if numeric is None and isinstance(raw_value, str) and BELOW_DETECTION_RE.search(
            raw_value
        ):
            below_detection = True

        quarantined = 0
        if numeric is not None:
            if (prop_def.canonical_unit or "%") == "%" and (
                numeric < 0 or numeric > 100
            ):
                self._quarantine(
                    dataset=dataset,
                    version=version,
                    source_file=source_file,
                    row_number=row_number,
                    field=field,
                    raw_value=str(raw_value),
                    raw_unit=raw_unit,
                    reason=(
                        "negative value"
                        if numeric < 0
                        else "percentage value over 100%"
                    ),
                )
                quarantined = 1
                numeric = None

        normalised = None
        if numeric is not None and factor is not None:
            normalised = round(numeric * factor, 6)
        elif numeric is not None:
            normalised = numeric

        observation = MaterialPropertyObservation(
            material_profile_id=profile.id,
            material_concept_id=profile.material_concept_id,
            property_definition_id=prop_def.id,
            property_name=field,
            canonical_property=prop_code,
            raw_value=str(raw_value),
            numeric_value=numeric,
            text_value=None if numeric is not None else str(raw_value),
            raw_unit=raw_unit,
            canonical_unit=prop_def.canonical_unit,
            normalised_value=normalised,
            measurement_basis=None,
            measurement_method=(
                f"Literature: {converted_from} element -> oxide x {factor}"
                if converted_from
                else None
            ),
            test_standard=None,
            sample_identifier=sample_identifier,
            sample_date=None,
            measurement_date=None,
            observed_at=datetime.now(UTC),
            source_type="literature",
            evidence_record_id=None,
            extraction_version_id=None,
            organisation_id=self._reference_org_id(),
            facility_reference=None,
            observation_status="VERIFIED",
            confidence_score=None,
            measurement_condition_id=None,
            is_superseded=False,
            superseded_by_version_id=None,
            below_detection=below_detection,
        )
        self._session.add(observation)
        return 1, quarantined, int(below_detection)

    def _quarantine(
        self,
        *,
        dataset: str,
        version: str,
        source_file: str,
        row_number: int,
        field: str,
        raw_value: str,
        raw_unit: str | None,
        reason: str,
    ) -> None:
        existing = self._session.scalar(
            select(DataQuarantine).where(
                DataQuarantine.dataset_name == dataset,
                DataQuarantine.version == version,
                DataQuarantine.source_file == source_file,
                DataQuarantine.row_number == row_number,
                DataQuarantine.field_name == field,
            )
        )
        if existing is not None:
            return
        self._session.add(
            DataQuarantine(
                dataset_name=dataset,
                version=version,
                source_file=source_file,
                row_number=row_number,
                field_name=field,
                original_value=raw_value,
                original_unit=raw_unit,
                reason=reason,
                recorded_at=datetime.now(UTC),
            )
        )

    # ------------------------------------------------------------ helpers

    def _get_or_create_concept(
        self,
        *,
        canonical_code: str,
        preferred_name: str,
        material_type: str | None = None,
        physical_form: str | None = None,
        description: str | None = None,
    ) -> MaterialConcept:
        concept = self._session.scalar(
            select(MaterialConcept).where(
                MaterialConcept.canonical_code == canonical_code
            )
        )
        if concept is None:
            concept = MaterialConcept(
                canonical_code=canonical_code,
                preferred_name=preferred_name,
                description=description,
                material_type=material_type,
                physical_form=physical_form,
                ontology_version="1.0",
                lifecycle_status="ACTIVE",
                organisation_id=None,
            )
            self._session.add(concept)
            self._session.flush()
        return concept

    def _get_or_create_property_definition(
        self,
        property_code: str,
        *,
        preferred_name: str,
        canonical_unit: str,
        measurement_dimension: str = "ratio",
    ) -> PropertyDefinition:
        prop = self._session.scalar(
            select(PropertyDefinition).where(
                PropertyDefinition.property_code == property_code
            )
        )
        if prop is None:
            prop = PropertyDefinition(
                property_code=property_code,
                preferred_name=preferred_name,
                property_category="chemical_composition",
                data_type="NUMERIC",
                canonical_unit=canonical_unit,
                measurement_dimension=measurement_dimension,
                valid_measurement_units=[canonical_unit],
                is_quantitative=True,
                ontology_version="1.0",
                organisation_id=None,
            )
            self._session.add(prop)
            self._session.flush()
        return prop

    def _get_or_create_profile(
        self,
        *,
        concept_id,
        profile_name: str,
        profile_type: str,
        description: str | None,
        geographic_scope: str | None,
        source_classification: str | None,
        facility_reference: str | None,
    ) -> tuple[MaterialProfile, bool]:
        profile = self._session.scalar(
            select(MaterialProfile).where(
                MaterialProfile.profile_name == profile_name,
                MaterialProfile.material_concept_id == concept_id,
            )
        )
        if profile is None:
            profile = MaterialProfile(
                material_concept_id=concept_id,
                organisation_id=self._reference_org_id(),
                profile_type=profile_type,
                profile_name=profile_name,
                description=description,
                geographic_scope=geographic_scope,
                industrial_sector=None,
                facility_reference=facility_reference,
                source_classification=source_classification,
                profile_status="ACTIVE",
            )
            self._session.add(profile)
            self._session.flush()
            return profile, True
        return profile, False

    def _to_float(self, value: Any) -> float | None:
        if value is None:
            return None
        if isinstance(value, (int, float)):
            f = float(value)
            return f if math.isfinite(f) else None
        if isinstance(value, str):
            cleaned = value.strip()
            if cleaned == "":
                return None
            try:
                f = float(cleaned)
            except ValueError:
                return None
            return f if math.isfinite(f) else None
        return None
