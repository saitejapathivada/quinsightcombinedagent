# Supervisor Agent - Docker Container for Bedrock AgentCore Runtime
# ARM64 architecture for better performance and cost efficiency

FROM public.ecr.aws/lambda/python:3.12-arm64

# Install system dependencies
RUN dnf update -y && \
    dnf install -y gcc python3-devel && \
    dnf clean all

# Set working directory
WORKDIR /var/task

# Copy agent code
COPY agents/supervisor/strands_agent.py .
COPY agents/supervisor/__init__.py ./agents/supervisor/
COPY prompts/supervisor/ ./prompts/supervisor/

# Copy root requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Set handler
CMD ["strands_agent.handler"]

