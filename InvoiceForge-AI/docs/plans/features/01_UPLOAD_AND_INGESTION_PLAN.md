# Feature Plan: Upload and Ingestion

## Covered Implemented Features
- Backend: F-01, F-02
- Frontend: F-01, F-02, F-16

## Goal
Deliver a reliable multi-format upload path with immediate preview and non-blocking processing kickoff.

## Current Implementation Snapshot
- Upload supports PDF, PNG, JPEG, WebP, and TIFF.
- Files are UUID-renamed and stored in upload directory.
- Pipeline is triggered in background after upload response.
- Frontend provides drag-drop, browse, file chip, and instant preview.

## Plan Tasks
1. Harden upload validation
- Enforce MIME + extension checks consistently.
- Standardize max-size error payload for frontend display.

2. Improve user feedback
- Show upload progress indicator and disable duplicate submit.
- Add explicit API error rendering for unsupported files and size overflow.

3. Reliability checks
- Ensure background kickoff updates status to processing quickly.
- Add retries for transient file I/O errors where safe.

## Acceptance Criteria
- Upload completes for supported file types under size limit.
- Invalid type and oversized file return predictable validation errors.
- Uploaded file renders in preview and processing starts without UI freeze.

## Risks and Mitigations
- Risk: Incorrect MIME detection for uncommon files.
- Mitigation: Validate both MIME and extension, with detailed error response.
