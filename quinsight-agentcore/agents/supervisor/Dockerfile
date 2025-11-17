# Supervisor Agent - Docker Container for Bedrock AgentCore Runtime
# ARM64 architecture for better performance and cost efficiency

FROM public.ecr.aws/docker/library/python:3.12-slim-bookworm

# Install system dependencies
RUN apt-get update && \
    apt-get install -y gcc python3-dev && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy root requirements first for better caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy agent code
COPY agents/supervisor/strands_agent.py .
COPY agents/supervisor/__init__.py .
COPY prompts/supervisor/ ./prompts/supervisor/

# Expose port for HTTP server
EXPOSE 8080

# Set environment variables for AgentCore
ENV PYTHONUNBUFFERED=1

# Run the Strands agent with BedrockAgentCoreApp
CMD ["opentelemetry-instrument", "python", "strands_agent.py"]

