# Feature Plan: OCR Pipeline

## Covered Implemented Features
- Backend: F-03

## Goal
Maintain high text extraction reliability across native PDFs and scanned images.

## Current Implementation Snapshot
- OCR strategy chain: pdfplumber, tesseract PDF/image, GPT vision fallback.
- Portable PDF rasterization fallback supports environments without Poppler.

## Plan Tasks
1. Strategy observability
- Log chosen strategy and text length for each run.
- Add counters for fallback frequency and OCR empty-output rate.

2. Accuracy improvements
- Add light pre-processing path for low-quality scans.
- Tune page limits and DPI defaults for balanced speed and quality.

3. Regression tests
- Add sample-based tests for text PDFs, scanned PDFs, and images.
- Validate non-empty OCR output threshold behavior.

## Acceptance Criteria
- OCR returns usable text for representative sample set.
- Strategy selection and fallback are visible in logs.
- No regression in average processing duration beyond agreed threshold.

## Risks and Mitigations
- Risk: Vision fallback cost and latency spikes.
- Mitigation: Trigger fallback only when deterministic OCR confidence is low.
