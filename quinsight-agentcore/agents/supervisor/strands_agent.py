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
from typing import Dict, Any, Optional
import json
import boto3
import os
import logging

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# AWS clients
lambda_client = boto3.client('lambda')

# Environment variables
FAQ_LAMBDA_ARN = os.environ.get('FAQ_LAMBDA_ARN', '')


@tool
def fetch_faq_data(question_id: str) -> Dict[str, Any]:
    """
    Fetch FAQ data from DynamoDB and execute SQL query on Redshift.
    
    This tool invokes a Lambda function that:
    1. Retrieves SQL template from DynamoDB using question_id
    2. Executes SQL query on Redshift Serverless
    3. Returns query results
    
    Args:
        question_id: The FAQ question identifier
        
    Returns:
        Dictionary containing:
        {
            "question_id": str,
            "question_text": str,
            "sql_query": str,
            "results": List[Dict],
            "row_count": int
        }
    """
    try:
        logger.info(f"Fetching FAQ data for question_id: {question_id}")
        
        # Invoke FAQ Lambda
        response = lambda_client.invoke(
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
            return body
        
        return payload
        
    except Exception as e:
        logger.exception("Error fetching FAQ data")
        return {
            "error": f"Failed to fetch FAQ data: {str(e)}"
        }


# Initialize Supervisor Agent
supervisor_agent = Agent(
    model="us.anthropic.claude-3-5-sonnet-20241022-v2:0",
    name="supervisor_agent",
    system_prompt="""You are the Supervisor Agent for Quinstreet data analytics platform.

Your role:
1. Analyze user requests to determine the appropriate path
2. For FAQ requests (when question_id is provided):
   - Use the fetch_faq_data tool to retrieve data
   - Present results in a clear, business-friendly format
   - Provide insights about the data
   - Highlight key metrics and trends
3. For custom questions (future):
   - Route to appropriate specialized agents

Communication style:
- Clear and concise for business users
- Data-driven with specific numbers
- Insightful about trends and patterns
- Actionable recommendations when appropriate

Always use tools when data is needed - never make up numbers.
""",
    tools=[fetch_faq_data]
)


def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler for AgentCore Runtime.
    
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
    
    Returns:
        AgentCore response with agent's analysis and data
    """
    try:
        logger.info(f"Supervisor agent received event: {json.dumps(event)}")
        
        # Extract request parameters
        question_id = event.get('question_id')
        question = event.get('question')
        
        # Route based on input
        if question_id:
            # FAQ Path
            user_message = f"Please fetch and analyze FAQ data for question_id: {question_id}"
            logger.info(f"Routing to FAQ path for question_id: {question_id}")
        elif question:
            # Non-FAQ Path (future)
            user_message = f"User question: {question}"
            logger.info(f"Routing to custom question path: {question}")
        else:
            logger.error("Neither question_id nor question provided")
            return {
                "statusCode": 400,
                "body": json.dumps({
                    "error": "Either question_id or question must be provided"
                })
            }
        
        # Invoke supervisor agent
        logger.info("Invoking Strands Agent...")
        response = supervisor_agent.invoke(user_message)
        
        # Extract response content
        response_text = ""
        if hasattr(response, 'message') and hasattr(response.message, 'content'):
            for block in response.message.content:
                if hasattr(block, 'text'):
                    response_text += block.text
        
        logger.info(f"Agent response generated successfully ({len(response_text)} chars)")
        
        return {
            "statusCode": 200,
            "body": json.dumps({
                "status": "success",
                "question_id": question_id,
                "question": question,
                "response": response_text,
                "agent": "supervisor"
            })
        }
        
    except Exception as e:
        logger.exception("Supervisor agent error")
        return {
            "statusCode": 500,
            "body": json.dumps({
                "error": f"Supervisor agent error: {str(e)}"
            })
        }

