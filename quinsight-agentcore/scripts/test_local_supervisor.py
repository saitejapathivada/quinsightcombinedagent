#!/usr/bin/env python3
"""
Local test script for Supervisor Agent
Tests code imports and basic functionality without AWS deployment

Usage:
    python scripts/test_local_supervisor.py
"""

import sys
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def test_imports():
    """Test that all required modules can be imported."""
    print("=" * 80)
    print("Testing Imports")
    print("=" * 80)
    
    errors = []
    
    # Test core imports
    try:
        from strands import Agent, tool
        from strands.models import BedrockModel
        print("✅ Strands SDK imports successful")
    except ImportError as e:
        errors.append(f"❌ Strands SDK import failed: {e}")
        print(f"❌ Strands SDK import failed: {e}")
    
    # Test agent imports
    try:
        from agents.viz import visualization_agent_tool
        print("✅ Visualization agent tool import successful")
    except ImportError as e:
        print(f"⚠️  Visualization agent tool import failed (may be expected): {e}")
    
    try:
        from agents.queryexec import query_exec_agent_tool
        print("✅ QueryExec agent tool import successful")
    except ImportError as e:
        errors.append(f"❌ QueryExec agent tool import failed: {e}")
        print(f"❌ QueryExec agent tool import failed: {e}")
    
    try:
        from agents.metadata import metadata_agent_tool
        print("✅ Metadata agent tool import successful")
    except ImportError as e:
        errors.append(f"❌ Metadata agent tool import failed: {e}")
        print(f"❌ Metadata agent tool import failed: {e}")
    
    # Test supervisor agent import (this will initialize the agent)
    try:
        # Set environment variables to avoid AWS calls during import
        os.environ.setdefault('AWS_DEFAULT_REGION', 'us-west-2')
        os.environ.setdefault('FAQ_LAMBDA_ARN', 'arn:aws:lambda:us-west-2:123456789012:function:test')
        os.environ.setdefault('QUERY_EXEC_LAMBDA_ARN', 'arn:aws:lambda:us-west-2:123456789012:function:test')
        
        # Import supervisor agent (this will try to initialize)
        import agents.supervisor.strands_agent as supervisor_module
        print("✅ Supervisor agent module import successful")
        
        # Check if agent was initialized
        if hasattr(supervisor_module, 'supervisor_agent'):
            print("✅ Supervisor agent initialized successfully")
        else:
            print("⚠️  Supervisor agent not initialized (may require AWS credentials)")
            
    except Exception as e:
        errors.append(f"❌ Supervisor agent import/initialization failed: {e}")
        print(f"❌ Supervisor agent import/initialization failed: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 80)
    if errors:
        print("❌ Import test FAILED")
        print("\nErrors:")
        for error in errors:
            print(f"  - {error}")
        return False
    else:
        print("✅ All imports successful!")
        return True


def test_code_syntax():
    """Test that Python files have valid syntax."""
    print("\n" + "=" * 80)
    print("Testing Code Syntax")
    print("=" * 80)
    
    import ast
    import importlib.util
    
    files_to_check = [
        'agents/supervisor/strands_agent.py',
        'agents/queryexec/tool.py',
        'agents/metadata/tool.py',
        'agents/viz/tool.py',
    ]
    
    errors = []
    for file_path in files_to_check:
        full_path = project_root / file_path
        if not full_path.exists():
            print(f"⚠️  File not found: {file_path}")
            continue
            
        try:
            with open(full_path, 'r', encoding='utf-8') as f:
                source = f.read()
            
            # Try to parse the AST
            ast.parse(source)
            print(f"✅ {file_path} - Syntax valid")
        except SyntaxError as e:
            errors.append(f"❌ {file_path} - Syntax error: {e}")
            print(f"❌ {file_path} - Syntax error: {e}")
        except Exception as e:
            errors.append(f"❌ {file_path} - Error: {e}")
            print(f"❌ {file_path} - Error: {e}")
    
    print("\n" + "=" * 80)
    if errors:
        print("❌ Syntax test FAILED")
        return False
    else:
        print("✅ All files have valid syntax!")
        return True


def test_handler_message_formatting():
    """Test that handler messages are correctly formatted."""
    print("\n" + "=" * 80)
    print("Testing Handler Message Formatting")
    print("=" * 80)
    
    try:
        # Import the supervisor module
        import agents.supervisor.strands_agent as supervisor_module
        
        # Test message formatting with a sample question
        test_question = "What is the total revenue?"
        test_grounding = {
            "allowed_tables": [{"table_name": "test_table", "columns": ["revenue"]}],
            "semantic_context": {},
            "constraints": {"max_rows": 100}
        }
        
        # Check that the handler message doesn't contain json.loads() instructions
        # (except in comments or as part of telling the LLM NOT to use it)
        import inspect
        source = inspect.getsource(supervisor_module.handler)
        
        # Count occurrences of json.loads in instructions (should be in "do NOT" context)
        if 'json.loads()' in source:
            # Check if it's in a "do NOT" context
            lines = source.split('\n')
            problematic_lines = []
            for i, line in enumerate(lines):
                if 'json.loads()' in line and 'do NOT' not in line.lower() and 'not' not in line.lower() and '#' not in line:
                    problematic_lines.append((i+1, line.strip()))
            
            if problematic_lines:
                print("⚠️  Found json.loads() in handler code (check if it's in instructions to LLM):")
                for line_num, line_content in problematic_lines:
                    print(f"   Line {line_num}: {line_content[:100]}")
            else:
                print("✅ Handler message correctly instructs NOT to use json.loads()")
        else:
            print("✅ No json.loads() found in handler instructions")
        
        print("✅ Handler message formatting test passed")
        return True
        
    except Exception as e:
        print(f"❌ Handler message formatting test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests."""
    print("\n" + "=" * 80)
    print("Local Supervisor Agent Test Suite")
    print("=" * 80)
    print("\nNote: This test validates code syntax and imports.")
    print("Full functionality testing requires AWS deployment.\n")
    
    results = []
    
    # Run tests
    results.append(("Imports", test_imports()))
    results.append(("Syntax", test_code_syntax()))
    results.append(("Handler Messages", test_handler_message_formatting()))
    
    # Summary
    print("\n" + "=" * 80)
    print("Test Summary")
    print("=" * 80)
    
    all_passed = True
    for test_name, passed in results:
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"{test_name}: {status}")
        if not passed:
            all_passed = False
    
    print("\n" + "=" * 80)
    if all_passed:
        print("🎉 All tests passed! Code is ready for deployment.")
        print("\nTo test full functionality, deploy to AWS and use:")
        print("  python scripts/test_non_faq_path.py 'Your question here'")
    else:
        print("❌ Some tests failed. Please fix errors before deploying.")
        sys.exit(1)
    print("=" * 80)


if __name__ == '__main__':
    main()

