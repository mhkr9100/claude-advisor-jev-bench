# Network-less sandbox for model-written code and for graders.
# Build: scripts/build_sandbox.sh (downloads the pinned wheels on the host, then builds offline).
FROM python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7
COPY wheels/ /tmp/wheels/
RUN pip install --no-cache-dir --no-index --find-links /tmp/wheels pandas==3.0.5 numpy==2.5.3 pytest==9.1.1 && rm -rf /tmp/wheels
USER 65534:65534
