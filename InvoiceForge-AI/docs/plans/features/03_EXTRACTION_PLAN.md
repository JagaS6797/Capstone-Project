# Feature Plan: LLM Extraction to Canonical JSON

## Covered Implemented Features
- Backend: F-04, F-08, F-16

## Goal
Produce stable canonical InvoiceData JSON from OCR text with minimal parse failures.

## Current Implementation Snapshot
- Extraction uses GPT-4o via LiteLLM proxy.
- Structured parsing handles fenced JSON and parse errors.
- Formatter enforces canonical schema via Pydantic coercion.

## Plan Tasks
1. Prompt and schema alignment
- Keep extraction prompt and schema fields synchronized.
- Add explicit defaults for optional fields.

2. Parse resilience
- Normalize markdown-fenced outputs before parsing.
- Add strict error classification for parse, validation, and coercion failures.

3. Quality gates
- Add fixture-driven extraction checks for common invoice variants.
- Track field completeness and confidence trends over time.

## Acceptance Criteria
- Canonical JSON shape is always returned or clearly marked for review.
- Parse failure rate stays below target threshold.
- Schema contract matches frontend types without breaking changes.

## Risks and Mitigations
- Risk: Model output drift after provider updates.
- Mitigation: Add regression fixtures and monitor extraction quality metrics.
