# Visualization Agent - Bedrock AgentCore Runtime Container
# 
# This container runs the viz agent as a Bedrock AgentCore runtime.
# It includes the viz agent code, prompts, and MCP tool configurations.

FROM public.ecr.aws/lambda/python:3.11

# Set working directory
WORKDIR ${LAMBDA_TASK_ROOT}

# Copy agent code
COPY agents/viz/ ${LAMBDA_TASK_ROOT}/agents/viz/
COPY agents/__init__.py ${LAMBDA_TASK_ROOT}/agents/

# Copy prompts for Claude
COPY prompts/viz/ ${LAMBDA_TASK_ROOT}/prompts/viz/

# Copy MCP server for Redshift tool
COPY mcp/ ${LAMBDA_TASK_ROOT}/mcp/

# Copy shared utilities if needed
COPY shared/ ${LAMBDA_TASK_ROOT}/shared/

# Install Python dependencies
COPY agents/viz/requirements.txt ${LAMBDA_TASK_ROOT}/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Set Python path
ENV PYTHONPATH="${LAMBDA_TASK_ROOT}:${PYTHONPATH}"

# Lambda handler
CMD ["agents.viz.app.lambda_handler"]

