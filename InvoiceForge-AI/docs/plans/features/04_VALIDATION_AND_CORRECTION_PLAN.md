# Feature Plan: Validation and Correction Loop

## Covered Implemented Features
- Backend: F-05, F-06
- Frontend: F-08, F-09

## Goal
Ensure deterministic correctness checks and controlled AI correction retries before final output.

## Current Implementation Snapshot
- Rule-based validation checks required fields and amount consistency.
- Confidence score is derived from required-field coverage and failed-rule penalties.
- Correction loop retries up to configured max attempts.
- UI shows validations and correction attempt details.

## Plan Tasks
1. Rule coverage expansion
- Add tests for edge cases in tax, subtotal, and rounding.
- Improve error details for easier reviewer action.

2. Correction governance
- Track correction success rate per attempt.
- Stop early when corrections worsen data quality.

3. UI clarity
- Highlight top blocking validation failures.
- Improve before-after readability for correction attempts.

## Acceptance Criteria
- Validation output is deterministic for identical input.
- Correction loop terminates within configured bound.
- Failed rules and correction reasons are clear to end users.

## Risks and Mitigations
- Risk: Repeated corrections without real improvement.
- Mitigation: Add quality checks between attempts and early stop conditions.
