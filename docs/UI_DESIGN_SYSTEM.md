# Shared UI design system

The approved Overview is the reference for the workspace. Frontend-only presentation changes preserve API contracts, polling, filtering, pagination, idempotency, reference navigation, cancellation, exports and upload handlers. There is no new provider, cloud or chart data request.

## Source ownership

- `frontend/src/design-system.css`: root color/type/spacing/control tokens and shared layout roles. `overview.css` is a compatibility import, not a second copy of the theme.
- `frontend/src/components/workspace.tsx`: PageHeader, StatCard, DataTable, StatusPill, EmptyState, SectionCard, LoadingSkeleton, ErrorState, ServiceChip and page render boundaries.
- `frontend/src/components/ui`: attributed shadcn-derived primitives with color references to shared tokens.
- `frontend/src/WorkspaceLayout.tsx`: common 56px header, collapsing 240px sidebar, scrollable navigation middle and pinned footer. OverviewLayout remains a compatibility export.
- Feature files own existing request/state/action behavior and pass saved values into those components.

## Roles

Body/control/nav text is 14px; secondary text is 13px; table headers/status pills are 12px; page titles are 24px; card titles 15px; stat numbers 28px. Weights are 400/500/600. Numbers use tabular numerals. Spacing tokens are 4/8/12/16/24/32px. Inputs/buttons are 36px, nav rows 34px, table rows 44px; compact secondary buttons use 32px. White cards use 8px radii, 1px #e3e8ee borders and a single visible 0 1px 2px rgba(10,37,64,.04) shadow. Content is capped at 1080px with 24px section gaps.

StatusPill owns label capitalization and semantic colors without changing stored status values. ServiceChip owns muted monospace service IDs. DataTable owns headers, row heights, hover, dividers and horizontal containment. Investigation rows retain their real fixed 40px open action; read-only measurement tables do not invent an open action. PageHeader supplies one top-level title and a one-line muted subtitle, with full subtitle in a title tooltip.

Forms retain their handlers/validation and use labels above controls, helper text below, indigo focus, and one primary action. The Applications header action is secondary while registration is primary; upload/publication buttons remain secondary. A new-investigation modal has only its existing submit as primary. Existing selected-source requirements and explicit runbook-publication acknowledgment remain intact.

## Page rollout and states

Reviewed in order: Investigations, Applications, Operations, Evaluation, Cache status, new-investigation, investigation detail. Overview was rechecked after extraction. All were captured at 1440px and 390px, with selected configuration, evidence and timeline states additionally reviewed. The detail grid has a 320px right metadata column at desktop width and stacks on narrow screens; logs/IDs use monospace.

Async pages show neutral skeleton blocks until their existing request completes. API failures render error states rather than declaring missing measurements or configurations empty. Empty states have one sentence and one action using an existing route/callback. PageBoundary catches render failures, resets on route changes and supplies a Suspense skeleton fallback. Evaluation reads bundled frozen results synchronously, so it has no artificial fetching delay; it reuses the same boundary/error/empty components. Existing Operations/Evaluation cards and tables were preserved instead of inventing chart series or a new analytics feature.

## Verification checkpoint

The final complete browser run passed 27 checks (36.2 seconds): twenty existing interaction checks plus seven targeted loading/empty/error tests. Existing display-heading assertions were updated for the new Applications, Evaluation and Saved cases titles; behavior assertions remained. Final build and Prettier passed. The existing nonfatal Lucide client-directive warnings remain. All tables now originate in DataTable. No page errors, document overflow or visible gradients were found in the desktop/mobile captures. The detail sidebar measured 320px; evidence logs resolved to a monospace font. All 87 protected evaluation/benchmark files retained their hashes.

No commit, push or original-runtime restart was performed for this rollout. Screenshots live in the operator output gallery, not in the application data or frozen evaluation directories.
