# Changelog

All notable changes to this project will be documented in this file.

## [0.0.1.0] - 2026-03-29

### Added
- Flask web application serving a single-page countdown timer (`app.py`, `templates/index.html`)
- Dark-themed UI with centered card layout, monospace MM:SS display, and semantic button colors (green/amber/red)
- Timer state machine: idle → running ↔ paused → idle, with start, pause, resume, and reset controls
- Duration input via minute (0–99) and second (0–59) number fields with silent clamping validation
- Red pulse animation on timer completion; timer stops at 00:00 without going negative
- Paused-state visual indicator (dimmed display with "PAUSED" label)
- Accessibility attributes: `aria-live="polite"`, `role="timer"`, `:focus-visible` outlines
- Security headers on all responses (X-Content-Type-Options, X-Frame-Options, CSP)
- 7 pytest unit tests for Flask route and DOM structure assertions
- 48 Playwright browser tests covering state transitions, edge cases, critical path E2E flows, and regression tests
- Project plan with CEO, Engineering, and Design reviews (`docs/plans/plan.md`, `docs/review.md`)
- `requirements.txt` pinning Flask==3.1.0
- `.gitignore` for Python, virtual environments, and build artifacts
