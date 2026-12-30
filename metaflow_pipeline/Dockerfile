FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    METAFLOW_HOME=/app/.metaflow \
    USERNAME=churniq \
    METAFLOW_USER=churniq

WORKDIR /app

# Install isolated Metaflow pipeline dependencies
COPY metaflow_pipeline/requirements.txt /app/metaflow_pipeline/requirements.txt
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r /app/metaflow_pipeline/requirements.txt

# Copy only the reused source utilities, dataset, and metaflow_pipeline package
COPY src/ /app/src/
COPY data/WA_Fn-UseC_-Telco-Customer-Churn.csv /app/data/WA_Fn-UseC_-Telco-Customer-Churn.csv
COPY metaflow_pipeline/ /app/metaflow_pipeline/

# Run as a dedicated non-root user so Metaflow tracks a clean local namespace
RUN useradd --create-home --shell /bin/bash churniq \
    && mkdir -p /app/.metaflow /app/metaflow_pipeline/artifacts \
    && chown -R churniq:churniq /app/.metaflow /app/metaflow_pipeline/artifacts

USER churniq

# Default command runs the full Metaflow DAG locally inside the Linux container
CMD ["python", "metaflow_pipeline/churn_flow.py", "run", "--data_path", "/app/data/WA_Fn-UseC_-Telco-Customer-Churn.csv", "--output_dir", "/app/metaflow_pipeline/artifacts"]
