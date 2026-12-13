---
name: pypi-release
description: Release Janome to PyPI from a dedicated release branch, including version tagging, package validation, publication, and the post-release development version bump.
---

# Release Janome to PyPI

Follow this sequence for a Janome PyPI release. The GitHub tag workflow generates the release notes and creates the prerelease. Keep documentation under `docs/` unchanged.

## Workflow

1. Check the worktree before changing branches. If it has uncommitted changes, stop and ask the developer to clean or commit them. Create a dedicated branch from the latest `master` and switch to it before editing files. Name it `release/{version}` when the target version is clear; otherwise use a unique `release/YYYYMMDD-HHmm` name, then ask for the target version. Do not reuse an existing branch.
2. Determine the exact release version from the developer's instructions. Do not infer or choose a version. If it is missing or ambiguous, ask the developer after switching to the release branch. Use the final `d.d.d` form with no development suffix.
3. Update only `src/janome/version.py` to the specified release version, then commit that change on the release branch.
4. Before tagging, inspect `.github/workflows/release-notes.yml` to confirm that pushing a `d.d.d` tag generates release notes and creates the GitHub prerelease. If the developer explicitly prohibits automated release notes or a GitHub prerelease, pause before tagging and explain what the workflow will do. Changes to the workflow require explicit direction from the developer.
5. Confirm the version tag is absent locally and on `origin`. Create it at the release-version commit and push it to `origin` to trigger the workflow.
6. Run the repository checks from `AGENTS.md` and build the release package:

   ```sh
   uv run pytest tests/
   uv run ruff check src/
   uv run ruff format --check src/ tests/
   uv run ty check src/
   uv build
   uvx twine check dist/*
   ```

   Check `dist/` before building; if it contains old files, inspect them and ensure only artifacts for this release will be uploaded. Confirm there is one source distribution and one wheel with the requested version. `uv build` runs Janome's configured Hatchling hook; do not rebuild the bundled dictionary separately.
7. After the build and validation succeed, report the version and artifact names and ask the developer to approve PyPI publication. Do not upload until approval is received.
8. After approval, verify that the tag workflow created the GitHub prerelease for the target version. If the workflow fails or the prerelease is missing after it completes, stop and report the state before uploading. Publish once with `uv publish`. Use PyPI Trusted Publishing when the environment is configured for it; otherwise use `UV_PUBLISH_TOKEN` from the environment or a secret manager. Never request a token in chat or print it. If credentials are unavailable, stop before upload. If the upload result is unclear, check PyPI before any retry. After a successful upload, update the existing GitHub Release to stable and latest with `gh release edit "$version" --prerelease=false --latest --verify-tag`. Verify it is published, is not a pre-release, and is marked latest. If the update fails, stop and report the state.
9. Verify the target version and both files on PyPI. Then increment `src/janome/version.py` to the next patch development version, following the repository's `X.Y.Z-dev` convention (for example, `0.5.2` becomes `0.5.3-dev`), and commit the post-release version change on the release branch. Do not change docs.
10. After the post-release version commit, update `CHANGES.txt` with the entries from the published GitHub release notes for the released version. Add a top section using the existing format (`* {version} ({YYYY.MM.DD})` followed by indented `- #...: ... (@handle)` entries). Preserve the release note's verified changes, PR numbers, and contributor handles; omit Markdown links and release-note section headings. Use the GitHub Release publication date. If the section for this version already exists, update it rather than adding a duplicate. Commit this changelog update separately on the release branch. Do not create or rewrite the GitHub release notes as part of this step.
11. Push the release branch to `origin` and create an Open, ready-for-review pull request targeting `master`; do not create it as a draft. Do not merge the release branch into `master`. Include a concise work history in the PR description covering the version/tag, checks and build results, PyPI publication verification, post-release development-version commit, and changelog update. Include direct links to the published package (`https://pypi.org/project/Janome/{release-version}/`) and the GitHub Release note (`https://github.com/mocobeta/janome/releases/tag/{release-version}`). Verify both links and release details before creating the PR, then report the PR URL without merging it.

## Boundaries

- A request to prepare a release is not approval to publish. Only publish after the explicit approval required in step 7.
- Leave release-note generation and GitHub prerelease creation to the tag workflow. The release procedure may promote the existing prerelease after a successful PyPI upload. Updating docs or pushing `master` requires explicit authorization.
- Never overwrite an existing PyPI version. If the version is already published, stop and ask for a new version.
