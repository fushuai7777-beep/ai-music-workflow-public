# Public Development Guide

This guide is the public developer-facing overview for AI Music Workflow Assistant.

It explains the architecture, workflow boundaries, development rules, release safety checks, and extension points that are safe to publish. The detailed internal change log is intentionally kept local-only in `docs/INTERNAL_DEVELOPMENT_LOG.md` and must not be committed.

## Project Goal

AI Music Workflow Assistant is a local-first workflow console for AI-assisted music production.

The first public version focuses on:

1. Creating and managing song projects.
2. Turning briefs into creative strategies.
3. Generating and reviewing lyric candidates.
4. Building Suno-ready Description, Tags, and Lyrics packages.
5. Driving Suno browser automation from a prepared logged-in browser.
6. Downloading and reviewing audio candidates.
7. Selecting final audio, archiving the project, and optionally preparing approved learning samples.
8. Keeping credentials, project files, producer material, and browser state local-only.

See the [README](../README.md) for the public source release and installation steps.

## Architecture

The project is organized around a Python workflow backend and a local web console.

Main components:

1. `ai_music_workflow/cli.py`
   Command-line entry points.

2. `ai_music_workflow/workflow.py`
   Core project workflow orchestration.

3. `ai_music_workflow/app_server.py`
   Local FastAPI console server.
   Keep fixed API routes such as `/api/config/models/test` before dynamic routes such as `/api/config/models/{provider_name}`. Otherwise FastAPI may treat `test` as a provider name and route model health checks into the model-save handler.

4. `ai_music_workflow/app_pages.py`
   HTML/CSS/JS page rendering for the local console.

5. `ai_music_workflow/models.py`
   Model provider routing and OpenAI-compatible model calls.

6. `ai_music_workflow/feishu.py`
   Feishu review and mobile communication integration.

7. `ai_music_workflow/suno.py` and `ai_music_workflow/suno_browser.py`
   Suno package handling and browser automation.

8. `ai_music_workflow/producer_profile.py`, `producer_learning.py`, and `producer_audio.py`
   Producer style library, learning memory, and audio analysis helpers.

9. `ai_music_workflow/release_safety.py`
   Public release safety scanning.

10. `desktop_app_shell/`
    Tauri shell scaffold for future desktop packaging.

## Local-Only Boundary

The public repository must never contain real credentials or private production material.

The complete file exclusion list is maintained in the
[release checklist](GITHUB_RELEASE_CHECKLIST.md#must-stay-local).

The public config file is `config.example.yaml`. It may contain environment variable names, model names, base URLs, and non-sensitive defaults, but never real keys.

## First-Time Development Setup

Follow the [README quick start](../README.md#快速开始), starting with the safe
mock flow before connecting real paid models, Feishu, or Suno.

For the regression suite, install `python -m pip install -r requirements-dev.txt`.
This adds NumPy for the optional audio-analysis tests; it is not required to
start the console. Keep Node.js on PATH for `tests/test_final_selection_ui.py`;
that test explicitly skips when Node.js is unavailable.

## Core Workflow

The intended workflow is:

1. Create a project from a brief.
2. Generate a creative strategy.
3. Generate lyric candidates.
4. Review lyrics in the App or through Feishu.
5. Generate the Suno package.
6. Review the Suno package.
7. Prepare the Suno browser.
8. Generate and download audio candidates.
9. Review all audio candidates.
10. Select the final version or regenerate.
11. Archive the project.
12. Submit learning material for explicit producer approval.

Human decisions should remain explicit at review points. The assistant can summarize and prepare decisions, but should not silently approve learning samples, rejected candidates, or final audio choices.

## Model Providers

The project supports multiple OpenAI-compatible model providers through local configuration.

Public documentation should only describe:

1. Provider name.
2. Base URL.
3. Environment variable name.
4. Model or endpoint identifier placeholder.
5. Whether the call may create external API cost.

Do not document real API keys, app secrets, resource IDs, endpoint IDs, or chat IDs.

## Feishu Mobile Review

Feishu is the first mobile review and communication surface.

Desktop remains the production workstation. Feishu is used for:

1. Reviewing lyrics.
2. Reviewing Suno packages.
3. Reviewing audio candidates.
4. Selecting final versions.
5. Sending project questions or feedback from mobile.

The App should also support the same review decisions internally so the workflow does not depend on Feishu.

## Suno Automation Boundary

Suno browser automation depends on a prepared browser session.

The user must:

1. Open the dedicated Chrome / Suno browser.
2. Log in to Suno.
3. Complete any first-run or hCaptcha verification.
4. Keep account settings, payment pages, and private libraries out of public demos.

The workflow should copy Suno package content into the correct fields without duplicating the Lyrics text or mixing unstructured draft text with formatted lyrics.

## Producer Learning Boundary

Producer learning is opt-in and review-gated.

The system should not automatically learn from:

1. Rejected audio candidates.
2. Unapproved regenerated variants.
3. Projects that were archived without learning approval.
4. Private raw style-library material that the producer did not place in the library intentionally.

Learning samples should be summarized, reviewed, and approved before entering long-term memory.

## Release Safety

Follow the [release checklist](GITHUB_RELEASE_CHECKLIST.md) before publishing.
The safety scan reads the existing packaging manifest without rewriting it.
Missing, invalid, or unsafe manifests must fail validation. Generate a manifest
explicitly with `python -m ai_music_workflow desktop-app-manifest` only when
preparing or updating packaging, then inspect its diff and run the scan.

## Public Documentation Set

Public docs should stay concise:

1. `README.md`
2. `docs/DEVELOPMENT.md`
3. `docs/GITHUB_RELEASE_CHECKLIST.md`
4. `docs/DESKTOP_APP_DECISION.md`
5. `docs/desktop_app_packaging_manifest.json`

Local-only docs:

1. `docs/INTERNAL_DEVELOPMENT_LOG.md`
2. `docs/2026-07-21-github-release-and-demo-video-plan.md`

The video script is a filming aid for the project owner and should not be uploaded to GitHub.

## Desktop App Direction

The intended desktop packaging direction is:

1. Tauri desktop shell.
2. PyInstaller Python backend sidecar.
3. Local FastAPI server bound to `127.0.0.1`.
4. Random local API token generated per server start.
5. Local credentials and runtime data excluded from installers, migration packages, and source releases.

The local web console remains useful as the development surface before the packaged desktop App is complete.

## UI Development Rules

The console should feel like a complete production workstation, not a temporary debug page.

Principles:

1. Keep the home workspace focused on the current action, project creation, and project list.
2. Keep settings in the settings center, not scattered through the workspace.
3. Keep review decisions in one clear review center.
4. Treat lyrics, Suno package, and audio candidates as review materials, not duplicate decision areas.
5. Use collapsible sections for history, debug output, and low-frequency tools.
6. Give every external side-effect button clear status feedback.
7. Keep button labels human-readable and avoid unexplained internal stage names.

## Encoding Hygiene

The project uses UTF-8 source files. Public docs and user-facing strings should be readable Chinese or stable English, never mojibake.

Rules:

1. Do not paste garbled compatibility strings directly into source code.
2. If a legacy mojibake variant must be supported, generate it at runtime from the clean UTF-8 source string.
3. When scanning for garbled text from PowerShell, keep the scanner script ASCII-only and express probe strings with Unicode escapes.
4. Treat long repeated question-mark runs and the Unicode replacement character as broken-text markers; single question marks in JavaScript, URLs, regexes, and help icons are normal.
5. After fixing text encoding, run a UTF-8 scanner plus `py_compile` on changed Python files.

## Regression Expectations

When changing workflow logic, run targeted tests plus a safe flow check.

Common checks:

```powershell
python -m py_compile ai_music_workflow/release_safety.py tests/test_workflow.py
python -m ai_music_workflow flow-self-check
python -m ai_music_workflow release-safety-check
```

When changing UI behavior, verify in the local browser and keep the main workflow unbroken.

When changing GitHub release files, verify the generated source archive boundary before recommending the release publicly.
