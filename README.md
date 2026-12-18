# jenkins-ci-demo

**Live: [ci.gen-kuro.com](https://ci.gen-kuro.com)**. The page shows which
Jenkins build is running right now: build number, commit, build time, and
deploy time.

Push to `main`, and a self-hosted Jenkins server on a Raspberry Pi 500 notices
within two minutes. It runs the tests, deploys that exact commit to a separate
Raspberry Pi 400, and then checks the public page to confirm it's live. Nobody
clicks anything.

![The ci-demo job in Jenkins: builds #1 to #5, with #4 red at the Test stage](docs/images/jenkins-builds.png)

## Why this exists

I searched my own job-application tracker for the CI/CD tools employers ask
for. Jenkins came up most often, and none of my other projects used it (they
all use GitHub Actions). So this project is built around the pipeline, not the
app. The app is deliberately tiny: a page that reports its own build. That way
the page itself is the proof that the commit Jenkins tested is the one that's
running.

## How it works

```mermaid
flowchart LR
    dev["git push<br/>to main"] --> gh["GitHub"]
    gh -- "polled every 2 min" --> j

    subgraph pi500 ["Raspberry Pi 500 (CI)"]
        j["Jenkins"] --> t["Test<br/>pytest in a venv"]
    end

    t -- "pass: SSH with a key that<br/>can run one script only" --> d

    subgraph pi400 ["Raspberry Pi 400 (homelab)"]
        d["deploy-ci-demo.sh<br/>docker compose build + up"] --> c["ci-demo container"]
        caddy["Caddy"] --> c
    end

    cf["Cloudflare Tunnel"] --> caddy
    user["Visitor"] --> cf
    j -. "Verify: page reports<br/>this commit?" .-> cf
```

| Stage | What happens | Fails when |
|---|---|---|
| **Trigger** | Jenkins asks GitHub every ~2 minutes whether `main` has a new commit | — |
| **Test** | Creates a fresh virtualenv, installs the dependencies, runs `pytest`. Results are published to Jenkins's Test Result page | Any test fails. The build stops here and **nothing is deployed** |
| **Deploy** | SSHes to the Pi 400 and sends `<commit> <build number>`. The Pi 400 checks out that exact commit, builds the Docker image with the build info baked in, and restarts only this one container | The commit isn't on `main`, the input is malformed, or the image doesn't build. The old container keeps running |
| **Verify** | Reads [`/build.json`](https://ci.gen-kuro.com/build.json) on the public site for up to 2 minutes, until it reports this build's commit | The site never shows the new commit: the container crashed, or routing is broken |

### Seeing the gate work

Build #4 in the screenshot above was a deliberate bug: a change to the health
check that answered `"okay"` instead of `"ok"`. `test_healthz` caught it, and
Deploy and Verify never ran, so the live site stayed on build #3. A
`git revert` produced build #5, which passed and deployed. The site went from
#3 straight to #5. The broken build never reached production.

## Design decisions

**Deploy the exact commit that was tested, not "the latest".** Jenkins sends
the Pi 400 the full commit hash it tested. If the Pi 400 deployed whatever
`main` happened to be at that moment, a push landing mid-build could put
untested code live.

**The deploy key can run one script and nothing else.** On the Pi 400, the
key is locked with `restrict,command="…/deploy-ci-demo.sh"`. Whatever command
Jenkins sends is ignored, and the script reads it as plain data. The script
only accepts exactly `<40-character commit> <number>`, and the commit must
already be on `main`. If someone stole the key, all they could do is
redeploy code that's already public. Deploys are serialized with `flock`, so
two can't overlap.

**Jenkins is built entirely from code.** Nothing is set up by clicking
through the web UI. My [`pi-ansible`](https://github.com/genkuroo/pi-ansible)
repo installs Jenkins, its plugins, its admin user, the deploy credential and
this job, using Configuration as Code (JCasC) and Job DSL. If the Pi 500 died,
one Ansible command would rebuild the same Jenkins. Secrets live in
ansible-vault, and Jenkins reads the deploy key from a root-owned file at
startup, so the key never appears in any config file.

**Polling, not a webhook.** A webhook would mean exposing Jenkins to the
internet so GitHub could reach it. Instead, Jenkins only listens on localhost
and my private Tailscale network, and it asks GitHub for changes itself. The
cost is up to two minutes of delay, which is fine for this project.

**The image is built on the Pi 400, not by Jenkins.** Giving the `jenkins`
user Docker access would effectively give it root on the Pi 500. Building on
the machine that runs the container avoids that and avoids pushing images
through a registry.

**CI runs on a separate machine from what it deploys to.** The Pi 500 does
CI; the Pi 400 runs the
[homelab](https://github.com/genkuroo/homelab-pi) sites. If a build goes
wrong, it can't take down the sites, and the Pi 400 only ever accepts the one
narrow command above.

## What's in this repo

| File | Purpose |
|---|---|
| [`Jenkinsfile`](Jenkinsfile) | The pipeline: Test → Deploy → Verify |
| [`app.py`](app.py) | Flask app: `/` (the page), `/build.json`, `/healthz` |
| [`tests/test_app.py`](tests/test_app.py) | 4 tests: the page shows the build, the JSON is right, the health check, and no crash when build info is missing |
| [`Dockerfile`](Dockerfile) | Python 3.12 slim + gunicorn; build info arrives as build args; runs as `nobody` |

Related code in other repos:
- **[pi-ansible](https://github.com/genkuroo/pi-ansible)**, `roles/jenkins`:
  installs and configures Jenkins on the Pi 500, including this job.
- **[homelab-pi](https://github.com/genkuroo/homelab-pi)**:
  `scripts/deploy-ci-demo.sh`, the compose service, and the Caddy route on
  the Pi 400.

## Running it locally

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest
```

## What I'd improve next

- **Test pull requests before they merge** (a multibranch pipeline), so a
  failing change never lands on `main` at all. Today the gate protects
  production, but `main` can still be briefly broken, as build #4 shows.
- **Build the Docker image in CI**, before deploy, so a broken Dockerfile
  fails earlier.
- **Add a linter** (such as `ruff`) as a stage before the tests.
- **Put a real app under Jenkins**, such as my stock tracker, once it has
  tests.

For the original plan and the decisions made along the way, see
[`docs/PLAN.md`](docs/PLAN.md).
