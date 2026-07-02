# Test Plan

## Objective
Validate correctness, resilience, and usability of invoice processing across backend and frontend.

## Test Levels
1. Unit tests
- Validation math checks for totals and line items
- Parser and normalizer behavior for dates, currency, and vendor fields
- Agent-level helper functions

2. Integration tests
- Upload endpoint to workflow completion
- Database persistence and retrieval by document id
- Review override endpoint updates

3. End-to-end tests
- Upload sample invoice and confirm final JSON is rendered
- Trigger mismatch invoice and verify correction path
- Confirm status progression in UI

## Core Scenarios
- Valid invoice with clean OCR text
- Scanned image invoice requiring OCR fallback
- Missing fields with low confidence
- Incorrect total requiring correction loop
- Unsupported file type and oversized file handling

## Non-Functional Checks
- Response times for small and medium invoices
- Error logging clarity and traceability
- Frontend behavior under backend timeout

## Exit Criteria
- Critical and high issues resolved
- No schema-breaking contract mismatches
- Core automated tests are green
- Demo scenarios run reliably at least 3 consecutive times
