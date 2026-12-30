---
name: pypi-prerelease
description: Prepare or publish Janome development builds on production PyPI using versions such as 0.5.4.dev0 and 0.5.4.dev1, then prepare the version update PR.
---

# Publish a Janome development build to PyPI

1. Determine the target version and intended source revision. Use the canonical [PEP 440 development release form](https://packaging.python.org/en/latest/specifications/version-specifiers/#developmental-releases) `X.Y.Z.devN`, with a non-negative integer for `N`. Use an exact version supplied by the developer. When asked for the next development build, use the requested base version, or derive it from the intended source if `JANOME_VERSION` is already in Janome's `X.Y.Z-dev` or `X.Y.Z.devN` form. Ask if the base is unclear. Read the published versions from the [PyPI Simple Index JSON API](https://docs.pypi.org/api/index-api/) at `https://pypi.org/simple/janome/` with `Accept: application/vnd.pypi.simple.v1+json`. For that base, start at `dev0` if no development build is listed, or increment the highest published `N` numerically. If the index lookup fails, resolve it before assigning a number. For a final `X.Y.Z` release, use the repository's `pypi-release` skill if available.
2. Check the [version-specific PyPI JSON endpoint](https://docs.pypi.org/api/json/#get-a-release) at `https://pypi.org/pypi/Janome/<version>/json`. A 404 is the expected result for an unpublished version. If the version exists, report the published files and stop. Treat other HTTP errors and network failures as an inconclusive check.
3. Prepare the release from the intended source in a disposable linked worktree created with `git worktree add --detach`. Use the current `HEAD` if the source is unspecified and the worktree is clean. Clarify the intended source if there are uncommitted changes that could belong in the release. Set `JANOME_VERSION` in `src/janome/version.py` to the exact target and commit the version change in that worktree. If the source already has that version, use the existing commit. Record the release commit and build from it. Hatchling reads this value for package metadata. Run the repository checks from `AGENTS.md` in that checkout. Build with `uv build --out-dir "$artifact_dir"` using a fresh output directory outside the checkout. The Hatchling hook packages the bundled dictionary.
4. Run `uvx twine check` on the two explicit artifact paths. Confirm that there is one wheel and one source distribution and that the wheel's `METADATA` and the sdist's `PKG-INFO` identify Janome and the exact development version. Report the release commit, version, check results, and filenames. For preparation-only requests, return the artifact paths and finish.

## Publication approval

5. Ask the developer to approve publishing the exact version and the two validated filenames to production PyPI. Show the release commit and validation results with the request, and state that the tag will be pushed to `origin` after publication is verified. Wait for an explicit reply approving this upload. An initial request to publish or an approval given before the artifacts were presented does not satisfy this step. The explicit PyPI publication approval is required for both the upload and the tag push. If approval is declined or absent, stop before either action. If the version, destination, or artifact contents change, validate the new publication candidate and request approval again.

## Upload and verify

6. Confirm that the exact version tag is absent locally and on `origin`. Stop and report a conflicting tag before upload. Recheck that the version is absent from PyPI immediately before the upload. Publish only the validated files with `uv publish --publish-url https://upload.pypi.org/legacy/ "$wheel" "$sdist"`. Use configured Trusted Publishing or an existing `UV_PUBLISH_TOKEN`, following the [uv publishing guide](https://docs.astral.sh/uv/guides/package/#publishing-your-package). If credentials are unavailable, report the blocker. Keep secrets out of chat and command output.
7. Verify the exact version, both filenames, and their SHA-256 digests against the version-specific PyPI JSON response. Report the public release page at `https://pypi.org/project/Janome/<version>/`. If the upload fails or its result is ambiguous, query the endpoint before considering a retry. If both files match, create the release tag and prepare the version update PR. If only some files appear, any digest differs, or the state remains uncertain, stop and report the observed state. Retry only after resolving the cause and confirming that neither file was published.

## Tag the published build

8. After receiving the developer's explicit PyPI publication approval in step 5 and verifying both files on PyPI, create an annotated local Git tag named exactly `X.Y.Z.devN` at the release commit used to build them. Verify the tag resolves to that commit and report the tag name and commit. Push only that tag with `git push origin "refs/tags/$version:refs/tags/$version"`. Verify that the remote tag resolves to the release commit. If tag creation or push fails, report the tag state and the successful PyPI publication before proceeding.

## Prepare the version update PR

9. After verifying both files on PyPI, prepare a PR targeting `main`. Use a dedicated local branch based on the latest `origin/main`. Update only `JANOME_VERSION` in `src/janome/version.py` to the version just published. If the base already contains that version, report that the update is already present. If the base has advanced to a later version or a different release series, report the discrepancy before changing it.
10. Check that the PR diff contains only the version change, run the repository checks from `AGENTS.md`, and commit the change. Prepare the PR title and body with the published version, the Git tag, the PyPI release link, and the verification results. Report the local branch and proposed PR text. Push the branch and open a PR when the developer explicitly requests it.

Janome's GitHub release-notes workflow generates notes for final-version tags. Obtain separate direction for creating a GitHub release.
