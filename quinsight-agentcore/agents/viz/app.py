#!/usr/bin/env python3
"""
Visualization Agent Tool - Test/Debug Entry Point

Test entry point for the Visualization Agent tool. In production, the Viz Agent
is used as a tool by the Supervisor Agent, not as a standalone runtime.

For production deployment, use agents/supervisor/strands_agent.py as the main
entry point. The Supervisor Agent imports visualization_agent_tool and uses it.
"""
import os
import sys
import json
import logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

try:
    from agents.viz import visualization_agent_tool
except ImportError as e:
    print(f"CRITICAL: Failed to import visualization_agent_tool: {e}", flush=True)
    print(f"Python path: {sys.path}", flush=True)
    import traceback
    print(traceback.format_exc(), flush=True)
    sys.exit(1)

logging.basicConfig(
    level=os.getenv('LOG_LEVEL', 'INFO').upper(),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


def main():
    """
    Test entry point for Visualization Agent tool.
    
    Allows testing the visualization tool independently without the Supervisor Agent.
    """
    logger.info("Visualization Agent Tool - Test Mode")
    logger.info("Note: In production, this tool is used by the Supervisor Agent")
    logger.info("See agents/supervisor/strands_agent.py for the main entry point")
    
    try:
        # Example test data
        example_query = "SELECT month, revenue FROM sales WHERE year = 2024"
        example_results = [
            {"month": "2024-01", "revenue": 100000},
            {"month": "2024-02", "revenue": 120000},
            {"month": "2024-03", "revenue": 150000}
        ]
        example_metadata = {"question_id": "1", "source": "faq_path"}
        
        logger.info("Testing visualization_agent_tool with example data")
        logger.info(f"Query: {example_query[:50]}...")
        logger.info(f"Results: {len(example_results)} rows")
        
        # Call the tool directly
        result = visualization_agent_tool(
            sql_query=example_query,
            results=example_results,
            metadata=example_metadata
        )
        
        # Parse and display result
        try:
            result_json = json.loads(result)
            print("\n" + "="*60)
            print("Visualization Agent Tool - Test Result")
            print("="*60)
            print(json.dumps(result_json, indent=2))
            print("="*60)
            logger.info("Test completed successfully")
        except json.JSONDecodeError:
            print("\n" + "="*60)
            print("Visualization Agent Tool - Test Result (Raw)")
            print("="*60)
            print(result)
            print("="*60)
            logger.warning("Response is not valid JSON")
        
    except KeyboardInterrupt:
        logger.info("Test interrupted by user")
    except Exception as e:
        error_msg = f"CRITICAL: Test error - {str(e)}"
        print(error_msg, flush=True)
        import traceback
        print(traceback.format_exc(), flush=True)
        logger.exception("Test error: %s", str(e))
        sys.exit(1)


if __name__ == "__main__":
    main()
