# CLAUDE.md

Guidance for Claude Code when working in this repository.

## What this is

A small Flask app whose only job is to display its own build provenance,
deployed by a self-hosted **Jenkins** on the Pi 500 to the Pi 400. Live at
https://ci.gen-kuro.com. `README.md` explains the pipeline and the design
decisions; `docs/PLAN.md` is the original plan, kept for history.

## Where the rest of the pipeline lives

- **Jenkins itself** (install, plugins, admin user, the `ci-demo-deploy`
  credential, and the `ci-demo` job) is code in `pi-ansible`'s `roles/jenkins`.
  Change the job there, never in the Jenkins web UI: JCasC overwrites UI edits
  on the next restart.
- **The receiving end** (the `ci-demo` compose service, the Caddy route,
  `scripts/deploy-ci-demo.sh`) is in `homelab-pi`.

## Rules

- Every push to `main` deploys to a public site once the tests pass. Run
  `pytest` before pushing.
- `/build.json`'s `commit` field is what the Verify stage reads. Don't rename
  it without changing the Jenkinsfile in the same commit.
- Keep secrets out of Groovy string interpolation: use single-quoted `sh`
  steps inside `withCredentials`.

## Conventions (inherited from `~/Code/CLAUDE.md`)

- **No AI attribution in commits/PRs.**
- **Sync the Obsidian vault note** (`~/Notes/MyVault/Projects/jenkins-ci-demo.md`)
  after every commit/push.
