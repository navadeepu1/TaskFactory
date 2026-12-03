FROM python:3.12-slim-bookworm

RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY setup.py /tmp/click-factory-setup.py
RUN python /tmp/click-factory-setup.py /workspace \
    && test "$(git -C /workspace rev-parse HEAD)" = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1" \
    && python -m pip install --no-cache-dir flit-core==3.12.0 pytest==8.3.4 \
    && python -m pip install --no-cache-dir --no-build-isolation --no-deps -e /workspace \
    && rm /tmp/click-factory-setup.py

WORKDIR /workspace
ENV PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1
