FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt requirements.lock.txt ./
RUN pip install --no-cache-dir -r requirements.lock.txt && useradd --uid 10001 --create-home appuser
COPY scientific-requirements.lock.txt ./
RUN python -m venv /opt/projectxrs-scientific && /opt/projectxrs-scientific/bin/pip install --no-cache-dir -r scientific-requirements.lock.txt
COPY app ./app
COPY migrations ./migrations
COPY migrate.py operations.py install_deposited.py ./
ARG ARTIFACT_MANIFEST_SHA256
RUN --mount=type=secret,id=projectxrs-original-part1_b64 --mount=type=secret,id=projectxrs-original-part2_b64 python install_deposited.py /run/secrets/projectxrs-original-part1_b64 /research-private "$ARTIFACT_MANIFEST_SHA256" /run/secrets/projectxrs-original-part2_b64
ENV SCIENTIFIC_PYTHON=/opt/projectxrs-scientific/bin/python
USER appuser
EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --limit-concurrency 32"]
