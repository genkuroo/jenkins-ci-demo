# Built on the Pi 400 by homelab-pi/scripts/deploy-ci-demo.sh, which Jenkins
# triggers over SSH after the tests pass. The build args are how the commit
# and build number get from Jenkins into the running page.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .
COPY templates templates

ARG GIT_COMMIT=unknown
ARG BUILD_NUMBER=
ARG BUILT_AT=unknown
ENV GIT_COMMIT=${GIT_COMMIT} \
    BUILD_NUMBER=${BUILD_NUMBER} \
    BUILT_AT=${BUILT_AT}

# Nothing here needs root.
USER nobody

EXPOSE 8080
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "1", "app:app"]
