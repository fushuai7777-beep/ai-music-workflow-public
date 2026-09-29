# v0.1-flow-passed

Date: 2026-06-13

This baseline marks the first stable checkpoint after the full workflow was proven usable through the local console.

Included in the baseline:

- Core workflow package
- Local web console
- Tests
- Documentation and setup guides
- Config templates and launch scripts

Excluded from version control and file snapshots:

- API keys and local secrets
- Project outputs
- Producer style library materials
- Chrome profiles
- Local dependency caches
- Render and temporary output

Verification before baseline:

- `python -m py_compile ai_music_workflow/app_server.py`
- `python -m unittest discover -s tests`
- Result: 88 tests OK
