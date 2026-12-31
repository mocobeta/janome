## Release procedure

Before starting the release, set `UV_PUBLISH_TOKEN` in the environment used to run the `pypi-release` skill.

1. Use the `pypi-release` skill in `.agents/skills/pypi-release/SKILL.md` to prepare a PyPI release. For example:

```text
Use the `pypi-release` skill to prepare the Janome 0.5.2 release for PyPI.
```

2. Review and merge the pull request created by the `pypi-release` skill.

3. Fetch the latest `origin/main` into the local repository.

4. Use the `janome-docs-update` skill in `.agents/skills/janome-docs-update/SKILL.md` to update the documentation for every release and open a draft pull request. For example:

```text
Use the `janome-docs-update` skill to update the documentation for Janome 0.5.2.
```

How it works: The `pypi-release` skill prepares the release on a dedicated branch, runs the project checks, creates a release tag, and builds the package. It requests approval before publishing to PyPI. After publication, it updates the development version and changelog, then opens a pull request for review. The `janome-docs-update` skill handles the separate documentation update and opens a draft pull request.

The release flow is shown below:

```mermaid
flowchart TD
    subgraph LocalMachine[Local machine]
        subgraph Manual[Manual actions]
            A[Start pypi-release skill]
            F[Approve PyPI publication]
            J[Review and merge release pull request]
            K[Fetch latest origin/main]
            L[Start janome-docs-update skill]
            N[Review, mark ready, and merge documentation pull request]
        end

        subgraph AgentSkill[Agent skill]
            B[Prepare release branch, set release version, and commit]
            C[Push version tag]
            D[Run checks and build package]
            G[Publish to PyPI and update GitHub Release]
            H[Verify PyPI, update development version and changelog]
            I[Open release pull request]
            M[Update documentation and open a draft pull request]
        end
    end

    subgraph GitHubActions[GitHub Actions]
        E[Generate release notes and create a pre-release]
    end

    subgraph Cloudflare[Cloudflare Pages]
        O[Build and deploy documentation]
    end

    A --> B --> C --> E --> D --> F --> G --> H --> I --> J --> K --> L --> M --> N --> O

    classDef manual fill:#fff3cd,stroke:#856404,color:#212529
    classDef skill fill:#d4edda,stroke:#155724,color:#212529
    classDef github fill:#dbeafe,stroke:#1d4ed8,color:#212529
    classDef cloudflare fill:#fce7f3,stroke:#be185d,color:#212529
    class A,F,J,K,L,N manual
    class B,C,D,G,H,I,M skill
    class E github
    class O cloudflare
```

## PyPI pre-release procedure

Use the [`pypi-prerelease` skill](.agents/skills/pypi-prerelease/SKILL.md) to publish a development build such as `0.6.2.dev0` to production PyPI. The publishing environment uses configured PyPI Trusted Publishing or an existing `UV_PUBLISH_TOKEN`.

1. Switch to the branch you want to publish. The skill uses that branch's `HEAD` as the build source and reads the exact development version (`X.Y.Z.devN`) from `JANOME_VERSION` in `src/janome/version.py` at that commit. For example:

   ```text
   Use the `pypi-prerelease` skill to publish the Janome development version in version.py from the current branch's HEAD.
   ```

   The skill stops if that version already exists on PyPI. It records the source branch and full commit ID, then runs the repository checks and builds and validates the wheel and source distribution in a detached worktree at that commit using the committed version.

2. Review the exact version, source and build commit IDs, artifact filenames, and check results. Explicitly approve publication after reviewing those details.
3. The skill checks that the version is absent from PyPI and that the matching Git tag is absent locally and on `origin`. It uploads the two validated files and checks their filenames and SHA-256 digests against PyPI. After verification, it creates an annotated tag at the build commit and pushes the tag to `origin`.
4. Review the draft pull request targeting `main` that advances `JANOME_VERSION` to the next development number, such as `0.6.2.dev1` after publishing `0.6.2.dev0`.

Development tags such as `0.6.2.dev0` leave GitHub release-note generation to the final `0.6.2` tag.
