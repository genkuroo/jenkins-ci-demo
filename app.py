"""A one-page app whose only job is to show which build of itself is running.

Jenkins bakes the commit, build number and build time into the Docker image as
environment variables (see the Dockerfile's build args). The deploy time is
the moment this process started, which is the moment the new container came
up. So after every pipeline run, this page is the visible proof that the code
Jenkins tested is the code that is live.
"""

import os
from datetime import datetime, timezone

from flask import Flask, jsonify, render_template

REPO_URL = "https://github.com/genkuroo/jenkins-ci-demo"

# Process start = container start = deploy time.
STARTED_AT = datetime.now(timezone.utc)


def build_info():
    commit = os.environ.get("GIT_COMMIT", "unknown")
    build = os.environ.get("BUILD_NUMBER", "")
    return {
        "commit": commit,
        "commit_short": commit[:7],
        "commit_url": f"{REPO_URL}/commit/{commit}" if commit != "unknown" else REPO_URL,
        "build_number": int(build) if build.isdigit() else None,
        "built_at": os.environ.get("BUILT_AT", "unknown"),
        "deployed_at": STARTED_AT.isoformat(timespec="seconds"),
    }


def create_app():
    app = Flask(__name__)

    @app.get("/")
    def index():
        return render_template("index.html", info=build_info(), repo_url=REPO_URL)

    # Machine-readable copy of the same data. The pipeline's last stage reads
    # this to check the deploy really went out (see the Jenkinsfile).
    @app.get("/build.json")
    def build_json():
        return jsonify(build_info())

    @app.get("/healthz")
    def healthz():
        return {"status": "okay"}

    return app


app = create_app()
