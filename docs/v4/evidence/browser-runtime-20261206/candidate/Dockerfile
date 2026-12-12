FROM mcr.microsoft.com/playwright/python@sha256:330d401ae23c905896a0c26c66c36fc971b621519e7b11b435a8328d7bf6e031
COPY wheels /wheels
COPY requirements.txt /requirements.txt
RUN python3 -m pip --isolated install --disable-pip-version-check --no-cache-dir --no-index --only-binary=:all: --find-links=/wheels -r /requirements.txt && python3 -m pip --isolated freeze --all > /v4-dependency-freeze.txt && rm -rf /wheels
