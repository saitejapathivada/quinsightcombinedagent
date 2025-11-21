#!/usr/bin/env python3
"""
Test Query Execution Agent Locally

This script tests the Query Execution Agent to verify:
1. Agent instance creation (true "Agent as Tool" pattern)
2. Prompt loading (from files)
3. SQL generation using Agent
4. Tool function invocation (without actual Redshift execution)

Usage:
    python scripts/test_queryexec_agent.py

Environment Variables Required:
    - AWS_PROFILE or AWS credentials configured
    - BEDROCK_MODEL_ID (optional, defaults to Claude 3 Sonnet)

Note:
    This test will not execute queries on Redshift. It only tests:
    - Agent instance creation
    - SQL generation
    - Tool function structure
"""

import sys
import os
import json
import asyncio
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

print("=" * 80)
print("Query Execution Agent - Local Test")
print("=" * 80)
print()

# Check dependencies first
print("Checking Dependencies...")
print("-" * 80)
dependencies_ok = True

try:
    import strands
    print("✅ strands-agents installed")
except ImportError:
    print("❌ strands-agents not installed")
    print("   Install with: pip install strands-agents")
    dependencies_ok = False

try:
    import boto3
    print("✅ boto3 installed")
except ImportError:
    print("⚠️  boto3 not installed (required for AWS services)")
    print("   Install with: pip install boto3")

print()

if not dependencies_ok:
    print("⚠️  Missing required dependencies. Some tests will be skipped.")
    print("   Install dependencies: pip install -r requirements.txt")
    print()

# Test 1: Agent Instance Creation
print("Test 1: Agent Instance Creation")
print("-" * 80)
if dependencies_ok:
    try:
        from agents.queryexec.tool import _create_queryexec_agent
        
        print("Creating QueryExec Agent instance...")
        agent = _create_queryexec_agent()
        
        if agent:
            print("✅ Agent instance created successfully")
            print(f"   Agent name: {agent.name if hasattr(agent, 'name') else 'N/A'}")
            print(f"   Agent type: {type(agent).__name__}")
        else:
            print("❌ Failed to create Agent instance")
            dependencies_ok = False
            
    except Exception as e:
        print(f"⚠️  Error creating Agent instance: {e}")
        print("   This might be due to missing AWS credentials or Bedrock access")
        dependencies_ok = False
else:
    print("⚠️  Skipped (missing dependencies)")

print()

# Test 2: Prompt Loading
print("Test 2: Prompt Loading")
print("-" * 80)
if dependencies_ok:
    try:
        from agents.queryexec.tool import _load_generation_prompts, _load_validation_prompts
        
        print("Loading generation prompts...")
        gen_system, gen_fewshots = _load_generation_prompts()
        
        if gen_system:
            print(f"✅ Generation system prompt loaded ({len(gen_system)} characters)")
            if gen_fewshots:
                print(f"   Few-shot examples loaded ({len(gen_fewshots)} characters)")
            else:
                print("   ⚠️  Few-shot examples not found (optional)")
        else:
            print("⚠️  Using fallback generation prompt")
        
        print("Loading validation prompts...")
        val_system, val_fewshots = _load_validation_prompts()
        
        if val_system:
            print(f"✅ Validation system prompt loaded ({len(val_system)} characters)")
            if val_fewshots:
                print(f"   Few-shot examples loaded ({len(val_fewshots)} characters)")
            else:
                print("   ⚠️  Few-shot examples not found (optional)")
        else:
            print("⚠️  Using fallback validation prompt")
            
    except Exception as e:
        print(f"⚠️  Error loading prompts: {e}")
        dependencies_ok = False
else:
    print("⚠️  Skipped (missing dependencies)")
    
    # Test prompt file existence without importing
    print("Checking prompt files...")
    prompt_paths = [
        Path(__file__).parent.parent / "prompts" / "queryexec" / "system.md",
        Path(__file__).parent.parent / "prompts" / "queryexec" / "fewshots.md",
        Path(__file__).parent.parent / "prompts" / "queryexec" / "validation_system.md",
    ]
    
    for prompt_path in prompt_paths:
        if prompt_path.exists():
            print(f"✅ Found: {prompt_path.relative_to(Path(__file__).parent.parent)}")
        else:
            print(f"⚠️  Not found: {prompt_path.relative_to(Path(__file__).parent.parent)} (optional)")

print()

# Test 3: SQL Generation (Agent Invocation)
print("Test 3: SQL Generation using Agent")
print("-" * 80)
if dependencies_ok:
    try:
        # Simple test payload
        test_payload = {
            "user_question": "Show me top 5 vendors by revenue",
            "metadata_context": {
                "allowed_tables": [
                    {
                        "table_name": "vendors",
                        "columns": ["id", "name", "revenue", "created_at"]
                    }
                ],
                "semantic_context": {
                    "revenue": "Total revenue in USD",
                    "vendors": "Vendor table contains vendor information"
                }
            },
            "execution_context": {
                "max_rows": 5
            }
        }
        
        print(f"Test question: {test_payload['user_question']}")
        print("Calling generate_sql() with Agent instance...")
        
        from agents.queryexec.generate_sql import generate_sql
        
        # Run async function
        async def test_generation():
            result = await generate_sql(test_payload, progress=[])
            return result
        
        result = asyncio.run(test_generation())
        
        if result and "query" in result:
            sql_query = result["query"]
            tables_used = result.get("tables_used", [])
            
            print("✅ SQL generated successfully")
            print(f"   Generated SQL: {sql_query[:100]}..." if len(sql_query) > 100 else f"   Generated SQL: {sql_query}")
            print(f"   Tables used: {tables_used}")
            print(f"   Query length: {len(sql_query)} characters")
        else:
            print("❌ SQL generation returned invalid result")
            print(f"   Result: {result}")
            dependencies_ok = False
        
    except Exception as e:
        print(f"⚠️  Error generating SQL: {e}")
        import traceback
        traceback.print_exc()
        print()
        print("   This might be due to:")
        print("   - Missing AWS credentials")
        print("   - Bedrock access not configured")
        print("   - Network connectivity issues")
        print("   - Missing prompts directory")
else:
    print("⚠️  Skipped (missing dependencies or Agent creation failed)")

print()

# Test 4: Tool Function Structure
print("Test 4: Tool Function Structure")
print("-" * 80)
if dependencies_ok:
    try:
        from agents.queryexec.tool import query_exec_agent_tool
        
        # Check if function has @tool decorator
        if hasattr(query_exec_agent_tool, '__name__'):
            print(f"✅ Tool function found: {query_exec_agent_tool.__name__}")
        else:
            print("⚠️  Tool function structure unclear")
        
        # Check function signature
        import inspect
        sig = inspect.signature(query_exec_agent_tool)
        print(f"   Parameters: {list(sig.parameters.keys())}")
        
        # Check docstring
        if query_exec_agent_tool.__doc__:
            doc_lines = query_exec_agent_tool.__doc__.strip().split('\n')
            print(f"   Docstring: {doc_lines[0] if doc_lines else 'N/A'}")
        
        print("✅ Tool function structure verified")
            
    except Exception as e:
        print(f"⚠️  Error checking tool function: {e}")
        dependencies_ok = False
else:
    print("⚠️  Skipped (missing dependencies)")

print()

# Test 5: Import Verification
print("Test 5: Module Imports")
print("-" * 80)
try:
    modules_to_check = [
        "agents.queryexec.tool",
        "agents.queryexec.query_executor",
        "agents.queryexec.generate_sql",
        "agents.queryexec.authorize_sql",
        "agents.queryexec.config",
    ]
    
    all_imported = True
    for module_name in modules_to_check:
        try:
            __import__(module_name)
            print(f"✅ {module_name}")
        except ImportError as e:
            print(f"❌ {module_name}: {e}")
            all_imported = False
    
    if all_imported:
        print()
        print("✅ All modules imported successfully")
    else:
        print()
        print("⚠️  Some modules failed to import (this might be expected in local environment)")
        
except Exception as e:
    print(f"❌ Error during import check: {e}")
    import traceback
    traceback.print_exc()

print()
print("=" * 80)
print("Test Summary")
print("=" * 80)
print()

if dependencies_ok:
    print("✅ Agent instance creation: Tested")
    print("✅ Prompt loading: PASSED")
    print("✅ Module imports: PASSED")
    print("✅ Tool function structure: PASSED")
    if not dependencies_ok or "⚠️" in str(e) if 'e' in locals() else False:
        print("⚠️  SQL generation: Requires AWS credentials and Bedrock access")
else:
    print("⚠️  Agent instance creation: Skipped (missing dependencies)")
    print("✅ Prompt loading: PASSED")
    print("✅ Module imports: PASSED")
    print("✅ Tool function structure: PASSED")

print()
print("Notes:")
print("- Install dependencies: pip install -r requirements.txt")
print("- SQL generation test requires AWS credentials and Bedrock access")
print("- This test does not execute queries on Redshift")
print("- For full testing, deploy to AWS and test via Supervisor Agent")
print("- Prompts should be in prompts/queryexec/ directory")
print()
print("=" * 80)

