# GitHub Release Checklist

Use this checklist for each source release. Version-specific notes belong on
the [GitHub release page](https://github.com/fushuai7777-beep/ai-music-workflow-public/releases),
and the current download is linked from the [README](../README.md).
Historical test results do not certify a later release.

## Release Gate

1. Run the regression suite and safe workflow check on the commit to release.
2. Verify a real project through brief, strategy, lyrics, Suno package,
   generation, audio review, final selection, and archive. Record the tested
   version and any unverified external integrations.
3. Run the release safety scan and inspect the files being committed.
4. Install the exact release source archive in a clean environment using the
   README. Check startup, model testing, review, and refresh in the browser;
   an HTTP health response alone does not prove these paths work.
5. Verify the published tag, notes, source archives, and release type.

Feishu mobile review and producer learning are optional. When testing learning,
confirm that material enters the library only after explicit approval.

## Safe To Include

- Application source and brand assets under `ai_music_workflow/`.
- `desktop_app_shell/` source, excluding generated build output.
- Tests, public documentation, and source maintenance tools.
- `README.md`, `requirements.txt`, and `config.example.yaml`.
- `start_local_console.cmd`, with no private path or credential.

The desktop shell is development source. Do not describe it as a released
installer until a built installer has been separately tested and scanned.

## Must Stay Local

- `config.yaml` and `.ai_music_workflow.secrets.json*`.
- `.ai_music_workflow.secrets.enc.json`.
- `.ai_music_workflow_model_health.json`.
- `.ai_music_workflow_library_paths.json`.
- `.ai_music_workflow_feishu_listener_status.json`.
- `.ai_music_workflow_workspace.json`.
- `projects/`, `producer_style_library/`, and `backups/`.
- `chrome_suno_profile/` and `.chrome-suno-automation-profile/`.
- `.app_deps/` and `desktop_launcher/`.
- `logs/`, `reports/`, `work/`, `tools/archive/`, `.tmp_*`, and `debug.log`.
- Generated desktop build output, dependency caches, and browser state.
- `docs/release_safety_report.json` and `docs/INTERNAL_DEVELOPMENT_LOG.md`.
- `docs/2026-07-21-github-release-and-demo-video-plan.md` (private filming script).
- Real keys, App Secret values, resource IDs, endpoint IDs, private chat data,
  customer audio, and producer-owned raw material in any other file.

`config.example.yaml` may contain environment-variable references, model names,
base URLs, placeholders, and non-sensitive defaults.

## Before Committing

```powershell
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests
python -m ai_music_workflow flow-self-check
python -m ai_music_workflow release-safety-check
git status --short
git diff
```

Keep Node.js on PATH to run the frontend behavior test; without Node.js,
that test explicitly skips. Do not report skipped tests as passed.

Require `ready=true`, `secret_hits=[]`, `absolute_path_hits=[]`, and
`tracked_forbidden_files=[]`. In a Git checkout, confirm that the
`tracked_release_boundary` check reports `tracked_checked=true`; a scan of an
extracted archive cannot verify the repository index.

The scan reads the existing `docs/desktop_app_packaging_manifest.json`.
It does not regenerate or repair it. When packaging policy changes, use
`python -m ai_music_workflow desktop-app-manifest` explicitly and review the
resulting diff before scanning again. `--write-report` writes only the local
safety report.

Stage only the explicit files reviewed for this change. Avoid `git add .` and
blanket directory staging. Then inspect the actual staged content:

```powershell
git diff --cached --stat
git diff --cached
```

If a local-only file is already tracked, `.gitignore` alone does not remove it
from source archives. Resolve that before publishing.

## After Publishing

1. Confirm the tag resolves to the tested commit. A candidate must have the
   prerelease badge; a formal release must not be marked draft or prerelease.
2. Check that README links and release notes describe the available delivery:
   source archive or installer, setup requirements, changes, and limitations.
3. Inspect the downloadable zip and tar.gz against the local-only boundary.
   Treat archive scanning as separate from checking the working directory.
4. Check repository visibility and download access from the intended audience's
   perspective. A release inside a private repository is not publicly accessible.

## Demo Materials

Use a prepared demo project. Review screenshots and recordings for credentials,
private chats, customer material, Suno account/payment pages, and raw style-library
files before sharing. Keep the filming script local-only.
