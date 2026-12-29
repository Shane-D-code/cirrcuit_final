# RC4 Network module repair

## Result

**PARTIALLY_VERIFIED.** The source API has organisation-scoped facilities, processes, resource flows, graph nodes/relationships and pathways. The current Network pages list facilities/processes/flows and show empty states, but do not expose the full create/edit workflows required by the mission. Facility `PATCH` is absent from the OpenAPI route declarations even though `FacilityUpdate` and `FacilityService.update_facility` exist. Process and resource-flow `PATCH` routes are declared. Browser CRUD and tenant-isolation journeys were not completed.

The circular resource SVG warnings were corrected: `marker-end` is `markerEnd` and all `letter-spacing` attributes are `letterSpacing` in `frontend/src/assets/illustrations/circular-resource-cycle.tsx`.

## Workflow matrix

| Workflow | Backend source/API | Frontend | Status |
|---|---|---|---|
| Organisation profile | `/api/v1/organisations/me` GET/PATCH | Administration screens exist | PARTIALLY_VERIFIED |
| Facility create/list/detail | `POST/GET /api/v1/knowledge-graph/facilities`, `GET .../{facility_id}` | List/detail only; no create control found | PARTIALLY_VERIFIED |
| Facility update | Service/schema exist; route absent | No update control | NOT_IMPLEMENTED end-to-end |
| Process create/list/detail/update | `POST/GET`, `GET/PATCH /api/v1/knowledge-graph/processes` | Current Network pages list/detail only | PARTIALLY_VERIFIED |
| Resource flow create/list/detail/update | `POST/GET`, `GET/PATCH /api/v1/knowledge-graph/resource-flows` | Current page lists only | PARTIALLY_VERIFIED |
| Graph relationships and evidence | graph node/relationship APIs, review actions | graph explorer present | PARTIALLY_VERIFIED |
| Resource opportunity CRUD | No complete user-facing workflow verified | Network screen does not provide it | BLOCKED |

No hardcoded sample network data was treated as a real record. We did not create fake facilities or flows to make the module appear populated.

## Verification

`npm run lint` passed. `npm run typecheck` passed. The backend full suite passed: **629 passed, 4 skipped**. The SVG property corrections are included in the production build. The absence of a browser runtime prevented route-by-route browser checks. No migration was required for these fixes.

## Remaining repair

Add the missing facility update route with the existing schema/service, then provide create/edit controls for facility, process and flow pages using the existing input types and mutation APIs. Add API integration coverage for ownership and permissions before marking Network verified.
