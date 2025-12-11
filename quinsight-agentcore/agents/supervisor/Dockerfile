# Supervisor Agent - Docker Container for Bedrock AgentCore Runtime
# ARM64 architecture for better performance and cost efficiency

FROM public.ecr.aws/docker/library/python:3.12-slim-bookworm

WORKDIR /app

# Environment variables
ENV PYTHONUNBUFFERED=1
# Ensure project root is on PYTHONPATH so 'observability' package is importable
ENV PYTHONPATH=/app

# Install system dependencies and AWS OpenTelemetry
RUN apt-get update && \
    apt-get install -y gcc python3-dev && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir aws-opentelemetry-distro>=0.10.1

# Create non-root user for security
RUN useradd -m -u 1000 bedrock_agentcore

# Copy application code (from build context root)
COPY agents/ ./agents/
COPY prompts/ ./prompts/
COPY shared/ ./shared/
COPY observability/ ./observability/

# Switch to non-root user
USER bedrock_agentcore

# AgentCore HTTP endpoint
EXPOSE 8080

# Health check using AgentCore /ping endpoint
HEALTHCHECK --interval=30s --timeout=3s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/ping', timeout=3)" || exit 1

# Run agent without OTEL wrapper so only Langfuse spans are emitted (single trace)
CMD ["python", "agents/supervisor/strands_agent.py"]

