"""
Supervisor Agent - Entry point for all user interactions

This agent:
1. Receives user requests (question_id OR question)
2. Routes to appropriate path:
   - FAQ path: If question_id is provided
   - Non-FAQ path: If question is provided (future)
3. Coordinates with tools/Lambda for data operations

Architecture:
    POST → Supervisor AgentCore Runtime (HTTPS)
    ↓
    Supervisor Agent (this file)
    ↓
    FAQ Tool (Lambda) → DynamoDB + Redshift
"""

from strands import Agent, tool
from strands.models import BedrockModel
from typing import Dict, Any, Optional
from pathlib import Path
import json
import boto3
import os
import logging
from bedrock_agentcore.runtime import BedrockAgentCoreApp

# Configure logging to output to stdout (for CloudWatch)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

# Initialize BedrockAgentCoreApp
app = BedrockAgentCoreApp()

# Environment variables
FAQ_LAMBDA_ARN = os.environ.get('FAQ_LAMBDA_ARN', '')

# AWS clients (initialized lazily to avoid module-level failures)
_lambda_client = None

def get_lambda_client():
    global _lambda_client
    if _lambda_client is None:
        # Get region from environment variable or default to us-west-2
        region = os.environ.get('AWS_REGION', os.environ.get('AWS_DEFAULT_REGION', 'us-west-2'))
        _lambda_client = boto3.client('lambda', region_name=region)
    return _lambda_client


@tool
def fetch_faq_data(question_id: str) -> Dict[str, Any]:
    """
    Fetch FAQ data from DynamoDB and execute SQL query on Redshift.
    
    This tool invokes a Lambda function that:
    1. Retrieves SQL template from DynamoDB using question_id
    2. Executes SQL query on Redshift Serverless
    3. Returns only query and data (no visualization)
    
    Args:
        question_id: The FAQ question identifier
        
    Returns:
        Dictionary containing:
        {
            "sql_query": str,
            "results": List[Dict],
            "question_id": str
        }
    """
    try:
        logger.info(f"Fetching FAQ data for question_id: {question_id}")
        
        # Invoke FAQ Lambda
        response = get_lambda_client().invoke(
            FunctionName=FAQ_LAMBDA_ARN,
            InvocationType='RequestResponse',
            Payload=json.dumps({
                'question_id': question_id
            })
        )
        
        # Parse response
        payload_str = response['Payload'].read().decode('utf-8')
        payload = json.loads(payload_str)
        
        if response['StatusCode'] != 200:
            error_msg = payload.get('errorMessage', 'Unknown error')
            logger.error(f"Lambda invocation failed: {error_msg}")
            return {
                "error": f"Lambda invocation failed: {error_msg}"
            }
        
        # Extract body if it's a Lambda proxy response
        if 'body' in payload:
            body = json.loads(payload['body']) if isinstance(payload['body'], str) else payload['body']
        else:
            body = payload
        
        # Extract only query + data (no visualization)
        # FAQ Lambda returns: {query, result, visualization}
        # We need: {sql_query, results}
        return {
            "sql_query": body.get("query", ""),
            "results": body.get("result", []),
            "question_id": question_id
        }
        
    except Exception as e:
        logger.exception("Error fetching FAQ data")
        return {
            "error": f"Failed to fetch FAQ data: {str(e)}"
        }


# Load system prompt from file
_prompt_path = Path(__file__).parent.parent.parent / 'prompts' / 'supervisor' / 'system.md'
_system_prompt = ""
if _prompt_path.exists():
    with open(_prompt_path, 'r') as f:
        _system_prompt = f.read()
else:
    _system_prompt = """You are the Supervisor Agent for Quinstreet data analytics platform.

For FAQ requests (question_id provided):
- Use fetch_faq_data tool
- Return structured JSON: {"query": "<sql>", "data": [...]}

For custom questions (question provided):
- Return: {"query": null, "data": [], "message": "Coming soon"}
"""

# Initialize BedrockModel and Agent
model = BedrockModel(
    model_id="anthropic.claude-3-5-sonnet-20241022-v2:0"  # Standard Bedrock model ID (no region prefix)
)

supervisor_agent = Agent(
    model=model,
    name="supervisor_agent",
    system_prompt=_system_prompt,
    tools=[fetch_faq_data],
    callback_handler=None
)


@app.entrypoint
async def handler(payload: Dict[str, Any]):
    """
    Handler for AgentCore Runtime (ASYNC required for streaming).
    
    Handles both payload formats:
    - Direct: {"question_id": "...", "question": "..."}
    - AWS SDK: {"input": {"question_id": "...", "question": "..."}}
    
    Expected input:
    {
        "question_id": "faq_001",  # For FAQ path
        "question": null
    }
    OR
    {
        "question_id": null,
        "question": "What is our revenue trend?"  # For non-FAQ path (future)
    }
    
    Yields:
        Structured JSON response as text stream
    """
    try:
        # Handle string payload
        if isinstance(payload, str):
            payload = json.loads(payload)
        
        logger.info(f"Supervisor agent received payload: {json.dumps(payload)}")
        
        # Handle AWS SDK format: {"input": {...}} or direct format: {...}
        if isinstance(payload, dict) and "input" in payload:
            payload = payload["input"]
        
        # Extract request parameters
        question_id = payload.get('question_id')
        question = payload.get('question')
        
        # Route based on input
        if question_id:
            # FAQ Path - fetch data and return structured response
            logger.info(f"Routing to FAQ path for question_id: {question_id}")
            
            # Directly call tool to get data
            faq_result = fetch_faq_data(question_id)
            
            # Check for errors
            if "error" in faq_result:
                logger.error(f"FAQ data fetch failed: {faq_result['error']}")
                result = {
                    "query": None,
                    "data": [],
                    "error": faq_result["error"]
                }
            else:
                # Return structured response
                result = {
                    "query": faq_result.get("sql_query", ""),
                    "data": faq_result.get("results", [])
                }
            
            # Return as JSON string
            yield json.dumps(result)
            
        elif question:
            # Non-FAQ Path (future - will route to SQL generation agent)
            logger.info(f"Routing to custom question path: {question}")
            
            # For now, return placeholder
            result = {
                "query": None,
                "data": [],
                "message": "Natural language query processing coming soon. Please use question_id for now."
            }
            yield json.dumps(result)
        else:
            logger.error("Neither question_id nor question provided")
            result = {
                "query": None,
                "data": [],
                "error": "Either question_id or question must be provided"
            }
            yield json.dumps(result)
        
    except Exception as e:
        logger.exception("Supervisor agent error")
        result = {
            "query": None,
            "data": [],
            "error": f"Supervisor agent error: {str(e)}"
        }
        yield json.dumps(result)



if __name__ == "__main__":
    # Run the BedrockAgentCoreApp server
    app.run()

