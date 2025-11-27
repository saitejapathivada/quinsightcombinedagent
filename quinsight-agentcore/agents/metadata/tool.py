"""
Metadata Agent Tool

Implements the Metadata Agent as a callable tool function for the Supervisor Agent.
Uses the Strands Agents SDK "Agents as Tools" pattern to provide metadata
grounding capabilities.

The tool converts natural language questions to structured grounding payloads
by loading instructions from DynamoDB and combining them with a system prompt.
"""

import json
import logging
import re
import os
import boto3
from pathlib import Path
from typing import Any, Dict, Optional

try:
    from strands import Agent, tool
except ImportError:
    raise ImportError("strands-agents is required. Install with: pip install strands-agents")

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Singleton agent instance for performance optimization
_metadata_agent_singleton = None
_metadata_instructions_cache = None

# AWS clients (initialized lazily)
_dynamodb_resource = None
_config_cache = None

def get_dynamodb_resource():
    """Get or create DynamoDB resource."""
    global _dynamodb_resource
    if _dynamodb_resource is None:
        region = os.environ.get('AWS_REGION', os.environ.get('AWS_DEFAULT_REGION', 'us-west-2'))
        _dynamodb_resource = boto3.resource('dynamodb', region_name=region)
    return _dynamodb_resource


def _load_config() -> dict:
    """
    Load configuration from env/dev.json.
    Caches the config for performance.
    
    Returns:
        Configuration dictionary
    """
    global _config_cache
    
    if _config_cache is not None:
        return _config_cache
    
    try:
        # Try multiple paths for config file
        config_paths = [
            Path('/app/env/dev.json'),  # Docker container path
        ]
        
        # Add path relative to this file location
        try:
            tool_file = Path(__file__).resolve()
            relative_path = tool_file.parent.parent.parent / 'env' / 'dev.json'
            config_paths.append(relative_path)
        except Exception as e:
            logger.debug("Could not resolve config path from __file__: %s", str(e))
        
        # Add paths relative to current working directory
        config_paths.extend([
            Path('env/dev.json'),
            Path('./env/dev.json')
        ])
        
        # Try to load config from file
        for config_path in config_paths:
            try:
                if config_path.exists() and config_path.is_file():
                    with open(config_path, 'r', encoding='utf-8') as f:
                        _config_cache = json.load(f)
                    logger.info("Loaded config from file: %s", config_path)
                    return _config_cache
            except Exception as e:
                logger.debug("Failed to load config from %s: %s", config_path, str(e))
                continue
        
        # If not loaded, use defaults
        logger.warning("Config file not found, using default model ID")
        _config_cache = {
            "bedrock_model_id": "anthropic.claude-3-sonnet-20240229-v1:0"
        }
        return _config_cache
        
    except Exception as e:
        logger.error(f"Failed to load config: {str(e)}", exc_info=True)
        # Return default config on error
        _config_cache = {
            "bedrock_model_id": "anthropic.claude-3-sonnet-20240229-v1:0"
        }
        return _config_cache


def _load_metadata_instructions(instructions_type: str = "default") -> Optional[str]:
    """
    Load metadata instructions from DynamoDB.
    
    Args:
        instructions_type: Type of instructions to load (default: "default")
        
    Returns:
        Instructions text string, or None if not found
    """
    global _metadata_instructions_cache
    
    # Cache check
    cache_key = instructions_type
    if _metadata_instructions_cache and cache_key in _metadata_instructions_cache:
        logger.debug(f"Using cached instructions for type: {instructions_type}")
        return _metadata_instructions_cache[cache_key]
    
    try:
        # Get table name from environment or use default
        table_name = os.environ.get('METADATA_INSTRUCTIONS_TABLE_NAME', 'quinstreet_metadata_instructions')
        table = get_dynamodb_resource().Table(table_name)
        
        logger.info(f"Loading metadata instructions from DynamoDB: table={table_name}, type={instructions_type}")
        
        response = table.get_item(
            Key={
                'instructions_type': instructions_type
            }
        )
        
        if 'Item' in response:
            instructions = response['Item'].get('Instructions', '')
            
            # Cache instructions
            if _metadata_instructions_cache is None:
                _metadata_instructions_cache = {}
            _metadata_instructions_cache[cache_key] = instructions
            
            logger.info(f"Loaded metadata instructions: type={instructions_type}, length={len(instructions)}")
            return instructions
        else:
            logger.warning(f"Metadata instructions not found for type: {instructions_type}")
            return None
            
    except Exception as e:
        logger.error(f"Failed to load metadata instructions from DynamoDB: {str(e)}", exc_info=True)
        return None


def _create_metadata_agent(instructions_type: str = "default") -> Agent:
    """
    Create and initialize Strands Agent for metadata grounding.
    
    Implements singleton pattern for performance. Agent is configured with
    Claude 3.5 Sonnet and loads system prompt from file + DynamoDB instructions.
    
    Args:
        instructions_type: Type of instructions to load (default: "default")
        
    Returns:
        Initialized Strands Agent instance (singleton)
        
    Raises:
        Exception: If agent initialization fails
    """
    global _metadata_agent_singleton
    
    # For MVP: use single singleton, but could make it per-instruction-type later
    if _metadata_agent_singleton is None:
        logger.info("Initializing Metadata Agent (singleton)")
        try:
            # Try multiple paths for system prompt
            prompt_paths = [
                Path('/app/prompts/metadata/system.md'),  # Docker container path
            ]
            
            # Add path relative to this file location
            try:
                tool_file = Path(__file__).resolve()
                relative_path = tool_file.parent.parent.parent / 'prompts' / 'metadata' / 'system.md'
                prompt_paths.append(relative_path)
                logger.debug("Trying relative path from tool.py: %s", relative_path)
            except Exception as e:
                logger.debug("Could not resolve path from __file__: %s", str(e))
            
            # Add paths relative to current working directory
            prompt_paths.extend([
                Path('prompts/metadata/system.md'),
                Path('./prompts/metadata/system.md')
            ])
            
            # Try to load system prompt from file
            system_prompt = None
            loaded = False
            for prompt_path in prompt_paths:
                try:
                    if prompt_path.exists() and prompt_path.is_file():
                        with open(prompt_path, 'r', encoding='utf-8') as f:
                            system_prompt = f.read()
                        logger.info("Loaded system prompt from file: %s", prompt_path)
                        loaded = True
                        break
                except Exception as e:
                    logger.debug("Failed to load prompt from %s: %s", prompt_path, str(e))
                    continue
            
            # If not loaded, use default prompt
            if not loaded or not system_prompt:
                logger.warning("System prompt file not found in any location, using default prompt")
                system_prompt = """You are a metadata grounding agent. Convert natural language questions to structured grounding payloads.

Your role is to analyze the user's question and extract structured information about:
- Tables involved
- Columns needed
- Joins required
- Filters to apply
- Grouping and aggregations
- Calculated formulas

Use the metadata instructions provided below to understand the available schema, columns, tables, joins, and formulas.

Return ONLY valid JSON matching the grounding payload structure - no explanations or text outside the JSON."""
            
            # Load instructions from DynamoDB
            db_instructions = _load_metadata_instructions(instructions_type)
            
            # Combine system prompt with DynamoDB instructions
            if db_instructions:
                system_prompt = system_prompt + "\n\n## Metadata Instructions\n\n" + db_instructions
                logger.info("Combined system prompt with DynamoDB instructions")
            else:
                logger.warning(f"No DynamoDB instructions found for type: {instructions_type}, using system prompt only")
            
            # Ensure system_prompt is set
            if not system_prompt:
                raise ValueError("system_prompt is not set - this should never happen")
            
            # Load model ID from config
            config = _load_config()
            model_id = config.get("bedrock_model_id", "anthropic.claude-3-sonnet-20240229-v1:0")
            logger.info(f"Using Bedrock model ID from config: {model_id}")
            
            _metadata_agent_singleton = Agent(
                model=model_id,
                name="quinsight_metadata_agent",
                description="Metadata Agent - Converts NL questions to grounding payloads",
                system_prompt=system_prompt
            )
            
            logger.info("Metadata Agent initialized successfully (singleton)")
            
        except Exception as e:
            logger.error("Failed to initialize Metadata Agent: %s", str(e))
            raise
    
    return _metadata_agent_singleton


def _parse_agent_response(response: Any) -> str:
    """
    Parse and format agent response into grounding payload JSON format.
    
    Args:
        response: Response from Strands Agent
        
    Returns:
        JSON string with grounding payload structure
    """
    try:
        # Extract text content from AgentResult - handle multiple response formats
        content = None
        
        # Try different response attribute patterns
        if isinstance(response, str):
            content = response
        elif isinstance(response, dict):
            content = json.dumps(response, default=str)
        elif hasattr(response, 'message'):
            message = response.message
            if isinstance(message, dict):
                if 'content' in message:
                    content_list = message['content']
                    content = ""
                    for block in content_list:
                        if isinstance(block, dict):
                            content += block.get('text', '')
                        elif hasattr(block, 'text'):
                            content += block.text
                elif 'text' in message:
                    content = message['text']
            else:
                if hasattr(message, 'content'):
                    content_list = message.content
                    content = ""
                    for block in content_list:
                        if isinstance(block, dict):
                            content += block.get('text', '')
                        elif hasattr(block, 'text'):
                            content += block.text
                elif hasattr(message, 'text'):
                    content = message.text
        elif hasattr(response, 'content'):
            content = response.content
        elif hasattr(response, 'text'):
            content = response.text
        
        if not content:
            logger.error(f"Could not extract content from response. Response type: {type(response)}")
            raise ValueError("No content found in response")
        
        # Clean up the text
        if isinstance(content, str):
            content = content.strip()
            # Remove markdown code blocks if present
            content = re.sub(r'```json\s*', '', content)
            content = re.sub(r'```\s*$', '', content)
            content = content.strip()
        
        # Try to parse as JSON
        try:
            parsed = json.loads(content)
            
            # Validate grounding payload structure (basic check)
            if isinstance(parsed, dict):
                # Ensure question field is present (will be added by supervisor if missing)
                logger.info("Parsed grounding payload successfully")
                return json.dumps(parsed, default=str, indent=2)
            else:
                raise ValueError("Response is not a dictionary")
                
        except json.JSONDecodeError:
            # Content is not JSON, try to extract JSON from text
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                try:
                    parsed = json.loads(json_match.group())
                    if isinstance(parsed, dict):
                        logger.info("Extracted grounding payload from text")
                        return json.dumps(parsed, default=str, indent=2)
                except json.JSONDecodeError:
                    pass
            
            # If we can't parse JSON, return error response
            logger.warning("Could not parse JSON from response")
            error_payload = {
                "error": "Failed to parse agent response as JSON",
                "raw_response": content[:500] if len(content) > 500 else content
            }
            return json.dumps(error_payload, default=str, indent=2)
            
    except Exception as e:
        logger.exception("Error parsing agent response: %s", str(e))
        error_payload = {
            "error": f"Failed to process grounding payload: {str(e)}"
        }
        return json.dumps(error_payload, default=str, indent=2)


@tool
def metadata_agent_tool(question: str, instructions_type: str = "default") -> str:
    """
    Convert natural language question to structured grounding payload.
    
    Loads metadata instructions from DynamoDB and uses them with the system prompt
    to convert the question into a structured payload with tables, columns, joins,
    filters, aggregations, and formulas.
    
    Args:
        question: Natural language question from the user
        instructions_type: Type of instructions to load from DynamoDB (default: "default")
        
    Returns:
        JSON string with grounding payload structure:
        {
            "tables": ["table1", "table2"],
            "columns": ["col1", "col2", "col3"],
            "joins": [{"type": "INNER", "table1": "...", "table2": "...", "condition": "..."}],
            "filters": [{"column": "...", "operator": "...", "value": "..."}],
            "group_by": ["col1"],
            "aggregations": [{"function": "SUM", "column": "revenue"}],
            "formulas": [{"name": "profit", "expression": "revenue - cost"}],
            "question": "original NL question"
        }
        
    Raises:
        ValueError: If required parameters are missing
    """
    try:
        logger.info("Metadata agent tool invoked: question_length=%d, instructions_type=%s", 
                   len(question) if question else 0, instructions_type)
        
        # Validate inputs
        if not question:
            raise ValueError("Missing required parameter: question")
        if not isinstance(question, str):
            raise ValueError("question must be a string")
        
        # Load instructions from DynamoDB (will cache)
        db_instructions = _load_metadata_instructions(instructions_type)
        
        # If instructions not found, return error payload
        if not db_instructions:
            logger.error(f"Metadata instructions not found for type: {instructions_type}")
            error_payload = {
                "error": f"Metadata instructions not found for type: {instructions_type}",
                "question": question
            }
            return json.dumps(error_payload, default=str, indent=2)
        
        # Get or create the metadata agent (will reload if instructions changed)
        # For MVP: singleton is fine, but note that instructions are loaded dynamically per call
        agent = _create_metadata_agent(instructions_type)
        
        # Build message for agent
        enhanced_message = f"""Convert the following natural language question into a structured grounding payload.

Question: {question}

Extract all required information and return ONLY valid JSON matching the grounding payload structure. Use relative date objects for relative dates (e.g., "last month" → {{"relative": "last", "unit": "month", "count": 1}}), NOT hardcoded dates. Include ALL columns needed for business logic. Include order_by, limit, and having when user intent requires them.

Return ONLY valid JSON - no explanations or text outside the JSON."""
        
        # Invoke the agent
        logger.info("Invoking metadata agent with question (length=%d)", len(question))
        response = agent(enhanced_message)
        
        # Log response type for debugging
        logger.info(f"Agent response type: {type(response)}")
        
        # Parse and format the response
        result = _parse_agent_response(response)
        
        # Ensure question is included in payload
        try:
            parsed_result = json.loads(result)
            if "question" not in parsed_result or not parsed_result["question"]:
                parsed_result["question"] = question
                result = json.dumps(parsed_result, default=str, indent=2)
        except json.JSONDecodeError:
            # If result is not valid JSON, it's already an error payload
            pass
        
        logger.info("Metadata grounding complete")
        return result
        
    except ValueError as e:
        logger.error("Validation error in metadata agent tool: %s", str(e))
        error_payload = {
            "error": f"Validation error: {str(e)}",
            "question": question if question else ""
        }
        return json.dumps(error_payload, default=str, indent=2)
    except Exception as e:
        logger.exception("Error in metadata agent tool: %s", str(e))
        error_payload = {
            "error": f"Metadata grounding failed: {str(e)}",
            "question": question if question else ""
        }
        return json.dumps(error_payload, default=str, indent=2)

