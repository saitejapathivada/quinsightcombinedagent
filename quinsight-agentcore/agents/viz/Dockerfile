# Visualization Agent - Bedrock AgentCore Runtime Container
# 
# This container runs the viz agent as an HTTP server for AgentCore.
# AgentCore expects containers to expose HTTP endpoints, not Lambda handlers.
# 
# Optimized per AWS best practices:
# - Pinned base image version
# - Minimal layers
# - Security updates
# - No unnecessary packages

# Pin Python version for reproducibility (per AWS best practices)
FROM python:3.11.10-slim

# Security: Install OS security updates
RUN apt-get update && apt-get upgrade -y && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy only requirements first (layer caching optimization)
COPY agents/viz/requirements.txt /app/requirements.txt

# Install Python dependencies in one layer (per Docker best practices)
RUN pip install --no-cache-dir --upgrade pip==24.3.1 && \
    pip install --no-cache-dir -r requirements.txt

# Copy agent code (including schema.py for structured output)
COPY agents/viz/ /app/agents/viz/
COPY agents/__init__.py /app/agents/

# Copy optimized prompts
COPY prompts/viz/ /app/prompts/viz/

# Set Python path
ENV PYTHONPATH="/app:${PYTHONPATH}"

# Expose port for AgentCore (as specified in config)
EXPOSE 8080

# Run HTTP server (not Lambda handler)
CMD ["python", "-m", "agents.viz.server"]

