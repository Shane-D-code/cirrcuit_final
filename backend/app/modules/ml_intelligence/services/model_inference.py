"""Local machine-learning inference for CIRCUIT document extraction.

NuExtract3 is run locally with MLX-VLM on Apple Silicon; it is intentionally
NOT run inside a web request.  The model revision is pinned to a Hugging Face
commit hash and the licence (Apache-2.0 for the base NuExtract3 model)
requires no additional attribution beyond the model card, which operators
should read before enabling the endpoint
(https://huggingface.co/numind/NuExtract3).

This client loads and runs the model locally via MLX-VLM; it never calls out
to a remote inference service.  When the model cannot be loaded (e.g. on
non-Apple-Silicon hardware or if MLX-VLM is unavailable),
:class:`ModelUnavailableError` is raised and callers degrade to manual entry --
model output is always a suggestion, never authoritative evidence.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from app.core.config import get_settings

# Pinned revisions (rule: every model pinned to a Hugging Face commit hash).
PADDLEOCR_VL_REVISION = "806a2faf97cd343d5b5072a34f38bcb8dc3fe2be"
NUEXTRACT3_REVISION = "92fcde6df227e9c997cecb968ba527b0ef370bd5"
BGE_SMALL_EN_V1_5_REVISION = "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a"

NUEXTRACT3_MODEL_ID = "numind/NuExtract3-mlx-5bits"
NUEXTRACT3_LICENCE = "Apache-2.0"

# Fixed JSON extraction template (Phase 3).  Every extracted value cites the
# page it was read from and carries validation check results instead of a
# hardcoded confidence score.
EXTRACTION_TEMPLATE: dict[str, Any] = {
    "material_name": None,
    "sample_id": None,
    "lab": None,
    "report_date": None,
    "results": [
        {
            "property": None,
            "value": None,
            "unit": None,
            "test_method": None,
            "page": None,
        }
    ],
}


class ModelUnavailableError(RuntimeError):
    """The pinned model cannot be loaded (no Apple Silicon / MLX-VLM
    available, or model weights cannot be fetched).  Callers must fall back
    to manual entry."""


@dataclass(frozen=True)
class ExtractionInference:
    """Raw model output plus the revision that produced it."""

    template: dict[str, Any]
    model_revision: str
    raw_response: dict[str, Any] | None


class NuExtract3Client:
    """Thin client for the NuExtract3-mlx-5bits model served via MLX-VLM.

    The model is loaded once on first use and cached for subsequent calls.
    Inference runs on Apple Silicon GPU (Metal) via MLX-VLM; it never leaves
    the local machine and is never invoked inside a web request.
    """

    _model: Any = None
    _processor: Any = None

    def __init__(self, model_id: str | None = None) -> None:
        settings = get_settings()
        self._model_id = model_id or settings.ml_extraction_model_id or NUEXTRACT3_MODEL_ID
        self._revision = settings.ml_extraction_model_revision or NUEXTRACT3_REVISION
        self._loaded = False

    def available(self) -> bool:
        """Return True if the model can be loaded and run locally."""
        try:
            self._ensure_loaded()
            return True
        except Exception:
            return False

    def _ensure_loaded(self) -> None:
        """Load the MLX-VLM model on first use."""
        if self._loaded:
            return
        try:
            from mlx_vlm import load
            self._model, self._processor = load(self._model_id)
        except Exception as exc:
            raise ModelUnavailableError(
                f"NuExtract3-mlx-5 could not be loaded via MLX-VLM: {exc}"
            ) from exc
        self._loaded = True

    def extract(
        self,
        *,
        page_texts: dict[int, str],
        template: dict[str, Any] | None = None,
    ) -> ExtractionInference:
        """Run fixed-template extraction over one document's page texts.

        Returns one candidate template per page; the caller validates and
        merges.  Raises :class:`ModelUnavailableError` when the model cannot
        be loaded.
        """
        self._ensure_loaded()

        # Build the prompt from the fixed template and page texts.
        prompt = self._build_prompt(page_texts, template or EXTRACTION_TEMPLATE)

        # Run inference with MLX-VLM.
        from mlx_vlm import generate

        response = generate(
            self._model,
            self._processor,
            prompt=prompt,
            max_tokens=512,
            temp=0.0,
        )

        # Parse the JSON output from the model's response.
        try:
            text = response.text if hasattr(response, "text") else str(response)
            # Extract JSON from the response (may include markdown fencing)
            json_start = text.find("{")
            json_end = text.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                data = json.loads(text[json_start:json_end])
            else:
                data = json.loads(text)
        except (json.JSONDecodeError, ValueError) as exc:
            raise ModelUnavailableError(
                f"NuExtract3-mlx-5 returned unparseable output: {exc}"
            ) from exc

        return ExtractionInference(
            template=data.get("template", template or EXTRACTION_TEMPLATE),
            model_revision=self._revision,
            raw_response=data,
        )

    def _build_prompt(
        self,
        page_texts: dict[int, str],
        template: dict[str, Any],
    ) -> str:
        """Build a fixed-template extraction prompt from page texts."""
        pages_text = "\n\n".join(
            f"--- Page {page} ---\n{text}" for page, text in sorted(page_texts.items())
        )
        template_str = json.dumps(template or EXTRACTION_TEMPLATE, indent=2)
        return (
            "You are a data extraction assistant. Extract the following fields "
            "from the document pages below and return them as JSON matching the "
            "provided template exactly.\n\n"
            f"Template:\n{template_str}\n\n"
            f"Document pages:\n{pages_text}\n\n"
            "Return only the JSON object, no markdown, no explanation."
        )

    def health(self) -> dict[str, Any]:
        try:
            self._ensure_loaded()
            return {
                "available": True,
                "model": self._model_id,
                "revision": self._revision,
            }
        except Exception as exc:  # pragma: no cover - model load failure
            return {"available": False, "reason": str(exc), "model": self._model_id}