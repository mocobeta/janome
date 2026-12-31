---
name: pypi-prerelease
description: Prepare or publish Janome development builds on production PyPI using versions such as 0.5.4.dev0 and 0.5.4.dev1, then open the version update PR.
---

# Publish a Janome development build to PyPI

1. Record the current branch and the full commit ID of its `HEAD`. If HEAD is detached, record the commit ID and report that there is no source branch. Read `JANOME_VERSION` from `src/janome/version.py` at that commit using `git show "$source_commit:src/janome/version.py"`. Use that exact value as the target version. It must use the canonical [PEP 440 development release form](https://packaging.python.org/en/latest/specifications/version-specifiers/#developmental-releases) `X.Y.Z.devN`, with a non-negative integer for `N`. If the value is missing, is invalid, or conflicts with a version requested by the developer, stop and report the discrepancy. For a final `X.Y.Z` release, use the repository's `pypi-release` skill if available.
2. Check the [version-specific PyPI JSON endpoint](https://docs.pypi.org/api/json/#get-a-release) at `https://pypi.org/pypi/Janome/<version>/json`. A 404 is the expected result for an unpublished version. If the version exists, report the published files and stop. Treat other HTTP errors and network failures as an inconclusive check.
3. Build from the recorded commit in a disposable linked worktree created with `git worktree add --detach "$worktree" "$source_commit"`. Use the committed source and version as-is. The recorded source commit is also the release commit. Hatchling reads `JANOME_VERSION` for package metadata. Run the repository checks from `AGENTS.md` in that checkout. Build with `uv build --out-dir "$artifact_dir"` using a fresh output directory outside the checkout. The Hatchling hook packages the bundled dictionary.
4. Run `uvx twine check` on the two explicit artifact paths. Confirm that there is one wheel and one source distribution and that the wheel's `METADATA` and the sdist's `PKG-INFO` identify Janome and the exact development version. Report the release commit, version, check results, and filenames. For preparation-only requests, return the artifact paths and finish.

## Publication approval

5. Ask the developer to approve publishing the exact version and the two validated filenames to production PyPI. Show the source branch name and its recorded HEAD commit ID, the full release commit ID used to build the artifacts in the detached worktree, and the validation results. If there is no source branch, say so and show the source commit ID. State that successful publication will be followed by pushing the tag to `origin` and opening the version update PR. Wait for an explicit reply approving this upload. An initial request to publish or an approval given before the artifacts were presented does not satisfy this step. The explicit PyPI publication approval is required for both the upload and the tag push. If approval is declined or absent, stop before either action. If the version, destination, release commit, or artifact contents change, validate the new publication candidate and request approval again.

## Upload and verify

6. Confirm that the exact version tag is absent locally and on `origin`. Stop and report a conflicting tag before upload. Recheck that the version is absent from PyPI immediately before the upload. Publish only the validated files with `uv publish --publish-url https://upload.pypi.org/legacy/ "$wheel" "$sdist"`. Use configured Trusted Publishing or an existing `UV_PUBLISH_TOKEN`, following the [uv publishing guide](https://docs.astral.sh/uv/guides/package/#publishing-your-package). If credentials are unavailable, report the blocker. Keep secrets out of chat and command output.
7. Verify the exact version, both filenames, and their SHA-256 digests against the version-specific PyPI JSON response. Report the public release page at `https://pypi.org/project/Janome/<version>/`. If the upload fails or its result is ambiguous, query the endpoint before considering a retry. If both files match, create the release tag and prepare the version update PR. If only some files appear, any digest differs, or the state remains uncertain, stop and report the observed state. Retry only after resolving the cause and confirming that neither file was published.

## Tag the published build

8. After receiving the developer's explicit PyPI publication approval in step 5 and verifying both files on PyPI, create an annotated local Git tag named exactly `X.Y.Z.devN` at the release commit used to build them. Verify the tag resolves to that commit and report the tag name and commit. Push only that tag with `git push origin "refs/tags/$version:refs/tags/$version"`. Verify that the remote tag resolves to the release commit. If tag creation or push fails, report the tag state and the successful PyPI publication before proceeding.

## Open the version update PR

9. After verifying both files on PyPI and confirming the remote release tag, prepare the version change for a PR targeting `main`. Use a dedicated local branch based on the latest `origin/main`. Increment the published version's development number by one, keeping `X.Y.Z` unchanged. For example, after publishing `0.6.1.dev0`, set only `JANOME_VERSION` in `src/janome/version.py` to `0.6.1.dev1`. If the base already contains the incremented version, report that the update is already present. If the base has advanced beyond the incremented version or to a different release series, report the discrepancy before changing it.
10. Check that the PR diff contains only the version change, run the repository checks from `AGENTS.md`, and commit the change. Push the version-update branch to `origin` and open a draft PR targeting `main` as part of the approved publication workflow. Use the incremented version in the title and include the published version, Git tag, PyPI release link, and verification results in the body. If a PR for the same branch and base is already open, report its URL. Verify and report the PR URL.

Janome's GitHub release-notes workflow generates notes for final-version tags. Obtain separate direction for creating a GitHub release.
