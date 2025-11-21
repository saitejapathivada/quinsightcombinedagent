#!/usr/bin/env python3
"""
Query Generation & Execution Agent

Converts natural language to SQL queries for Amazon Redshift using
AWS Bedrock AgentCore and Claude 3 Sonnet.

Follows AWS Best Practices:
- OpenTelemetry instrumentation for observability
- Structured logging with JSON format
- Proper error handling and retries
- IAM least-privilege access
"""

import os
import json
import time
import logging

from bedrock_agentcore.runtime import BedrockAgentCoreApp
from starlette.responses import JSONResponse

# OpenTelemetry imports (AWS best practice for observability)
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter

# Local imports
from agents.queryexec.config import Config
from agents.queryexec.agent_graph import process_query

# Initialize OpenTelemetry (AWS best practice)
trace.set_tracer_provider(TracerProvider())
tracer = trace.get_tracer(__name__)

# Configure OTLP exporter (sends traces to AWS X-Ray via CloudWatch)
if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
    otlp_exporter = OTLPSpanExporter()
    span_processor = BatchSpanProcessor(otlp_exporter)
    trace.get_tracer_provider().add_span_processor(span_processor)

# Initialize AgentCore application
app = BedrockAgentCoreApp()

# Configure structured logging (AWS best practice)
logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Health check endpoint
async def health_check(request):
    """Health check for ALB."""
    return JSONResponse({
        "status": "healthy",
        "service": "QueryExecAgent",
        "version": "1.0.0"
    })

app.add_route("/health", health_check, methods=["GET"])
app.add_route("/", health_check, methods=["GET"])

@app.entrypoint
async def main(payload: dict):
    """
    AgentCore entrypoint - processes natural language queries.
    
    NEW SIMPLIFIED ARCHITECTURE (Post Metadata Agent Integration):
    1. Receive pre-validated input from Metadata & Semantics Agent
    2. Generate SQL using Claude 3 Sonnet
    3. Authorize SQL against metadata context
    4. Execute if authorized, return warning if not
    
    Follows AWS Best Practices:
    - OpenTelemetry tracing for observability
    - Structured error handling
    - Authorization before execution
    - Least-privilege access control
    
    Args:
        payload: Clean input from Metadata Agent:
            {
                "user_question": "...",
                "metadata_context": {...},
                "execution_context": {...}
            }
    
    Returns:
        Query execution results with SQL, authorization status, and data
    """
    user_question = payload.get('user_question', 'Unknown query')
    
    # Create root span for observability (AWS best practice)
    with tracer.start_as_current_span("queryexec_agent.main") as span:
        span.set_attribute("user_question", str(user_question)[:100])
        span.set_attribute("agent.name", "QueryExecAgent")
        
        logger.info(f"=" * 70)
        logger.info(f"Received query: {user_question}")
        logger.info(f"=" * 70)
        
        try:
            # Process query: generate → authorize → execute
            logger.info("Processing query through new workflow...")
            result = await process_query(payload)
            
            # Add metrics to span
            perf = result.get("performance", {})
            span.set_attribute("sql.generation_ms", perf.get("sql_generation_ms", 0))
            span.set_attribute("sql.authorization_ms", perf.get("authorization_ms", 0))
            span.set_attribute("query.execution_ms", perf.get("query_execution_ms", 0))
            span.set_attribute("total.ms", perf.get("total_ms", 0))
            span.set_attribute("status", result.get("result", {}).get("status", "unknown"))
            span.set_attribute("authorized", result.get("result", {}).get("authorized", False))
            
            logger.info(f"Query processed: {result.get('result', {}).get('status', 'unknown')}")
            logger.info(f"=" * 70)
            
            return result
            
        except Exception as e:
            # Record error in span (AWS best practice)
            span.set_attribute("error", True)
            span.set_attribute("error.message", str(e))
            span.set_attribute("status", "error")
            
            logger.error(f"Error processing query: {str(e)}", exc_info=True)
            
            # Production error response
            return {
                "result": {
                    "status": "ERROR",
                    "user_question": user_question,
                    "error_message": str(e),
                    "error_type": type(e).__name__
                },
                "generated_sql": {
                    "query": None,
                    "tables_used": []
                },
                "query_results": {
                    "columns": [],
                    "row_count": 0,
                    "data": []
                }
            }

# Startup logging
logger.info("=" * 70)
logger.info(f"AgentCore Runtime: QueryExecAgent")
logger.info(f"Model: {Config.BEDROCK_MODEL_ID}")
logger.info(f"Redshift: {Config.REDSHIFT_HOST}:{Config.REDSHIFT_PORT}/{Config.REDSHIFT_DATABASE}")
logger.info("=" * 70)

if __name__ == "__main__":
    """
    Start the AgentCore server using Uvicorn.
    This block only runs when the script is executed directly (not imported).
    """
    import uvicorn
    
    port = int(os.getenv("PORT", 8080))
    
    logger.info(f"Starting Uvicorn server on port {port}")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=port,
        log_level=Config.LOG_LEVEL.lower()
    )

