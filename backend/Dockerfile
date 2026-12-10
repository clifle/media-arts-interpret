FROM python:3.11-slim

WORKDIR /app
# System deps for pandas/openpyxl wheels are already included in slim+pip.
COPY pyproject.toml README.md ./
COPY app ./app
RUN pip install --no-cache-dir -e ".[graph,vectors,ai]"

COPY . .
EXPOSE 8000
CMD ["uvicorn", "app.platform.api:app", "--host", "0.0.0.0", "--port", "8000"]
