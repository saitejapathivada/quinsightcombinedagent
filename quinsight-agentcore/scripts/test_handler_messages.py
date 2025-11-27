#!/usr/bin/env python3
"""
Test script to verify handler messages don't contain json.loads() instructions
"""

import sys
import re
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def test_handler_messages():
    """Test that handler messages don't instruct the LLM to use json.loads()."""
    print("=" * 80)
    print("Testing Handler Messages")
    print("=" * 80)
    
    supervisor_file = project_root / "agents" / "supervisor" / "strands_agent.py"
    
    if not supervisor_file.exists():
        print(f"❌ File not found: {supervisor_file}")
        return False
    
    with open(supervisor_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Find all agent_message assignments
    errors = []
    warnings = []
    
    # Check for json.loads() in handler messages (should only be in "do NOT" context)
    lines = content.split('\n')
    in_agent_message = False
    agent_message_start = None
    
    for i, line in enumerate(lines, 1):
        # Detect start of agent_message
        if 'agent_message = f"""' in line or 'agent_message = """' in line:
            in_agent_message = True
            agent_message_start = i
        
        # Detect end of agent_message
        if in_agent_message and '"""' in line and line.count('"""') >= 2:
            # Check if this line ends the message
            if line.strip().endswith('"""'):
                in_agent_message = False
                agent_message_end = i
                
                # Extract the message
                message_lines = lines[agent_message_start-1:agent_message_end]
                message_text = '\n'.join(message_lines)
                
                # Check for problematic json.loads() instructions
                if 'json.loads()' in message_text:
                    # Check if it's in a "do NOT" context
                    context_lines = []
                    for msg_line in message_lines:
                        if 'json.loads()' in msg_line:
                            # Check surrounding context
                            line_idx = message_lines.index(msg_line)
                            context = '\n'.join(message_lines[max(0, line_idx-2):min(len(message_lines), line_idx+3)])
                            
                            # Check if it's in a negative context
                            if 'do NOT' in context.lower() or 'not' in context.lower() or 'do not' in context.lower():
                                warnings.append(f"Line {agent_message_start + line_idx}: json.loads() found in 'do NOT' context (OK)")
                            else:
                                errors.append(f"Line {agent_message_start + line_idx}: json.loads() found WITHOUT 'do NOT' context:\n  {msg_line.strip()}")
        
        # Also check for standalone json.loads() instructions
        if 'json.loads()' in line and 'do NOT' not in line.lower() and 'not' not in line.lower() and '#' not in line:
            # Check if it's in a comment or string literal
            if not (line.strip().startswith('#') or '"""' in line or "'''" in line):
                # Check if it's in an agent_message context
                if in_agent_message:
                    # Check if it's part of a "do NOT" instruction
                    context = '\n'.join(lines[max(0, i-3):min(len(lines), i+3)])
                    if 'do NOT' not in context.lower() and 'do not' not in context.lower():
                        errors.append(f"Line {i}: json.loads() instruction found in agent message:\n  {line.strip()}")
    
    print("\n" + "=" * 80)
    print("Results")
    print("=" * 80)
    
    if warnings:
        print(f"\n⚠️  Warnings ({len(warnings)}):")
        for warning in warnings:
            print(f"  {warning}")
    
    if errors:
        print(f"\n❌ Errors ({len(errors)}):")
        for error in errors:
            print(f"  {error}")
        print("\n❌ Handler messages contain json.loads() instructions!")
        print("   The supervisor agent cannot execute Python code.")
        print("   Please ensure all handler messages tell the LLM to pass JSON strings directly.")
        return False
    else:
        print("\n✅ No problematic json.loads() instructions found!")
        print("   Handler messages correctly instruct the LLM to pass JSON strings directly.")
        return True


def test_message_content():
    """Test that handler messages contain correct instructions."""
    print("\n" + "=" * 80)
    print("Testing Message Content")
    print("=" * 80)
    
    supervisor_file = project_root / "agents" / "supervisor" / "strands_agent.py"
    
    with open(supervisor_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Check for key phrases
    required_phrases = [
        "pass JSON strings directly",
        "tools handle parsing internally",
        "Do NOT try to execute Python code"
    ]
    
    found_phrases = []
    for phrase in required_phrases:
        if phrase.lower() in content.lower():
            found_phrases.append(phrase)
            print(f"✅ Found: '{phrase}'")
        else:
            print(f"⚠️  Missing: '{phrase}'")
    
    if len(found_phrases) == len(required_phrases):
        print("\n✅ All required phrases found!")
        return True
    else:
        print(f"\n⚠️  Only {len(found_phrases)}/{len(required_phrases)} required phrases found")
        return False


def main():
    """Run all tests."""
    print("\n" + "=" * 80)
    print("Handler Message Validation Test")
    print("=" * 80)
    print("\nThis test verifies that handler messages don't instruct the LLM")
    print("to use json.loads(), since Strands agents cannot execute Python code.\n")
    
    test1_passed = test_handler_messages()
    test2_passed = test_message_content()
    
    print("\n" + "=" * 80)
    print("Summary")
    print("=" * 80)
    
    if test1_passed and test2_passed:
        print("✅ All tests passed! Handler messages are correct.")
        print("\nThe code is ready for deployment.")
        return 0
    else:
        print("❌ Some tests failed. Please fix handler messages before deploying.")
        return 1


if __name__ == '__main__':
    sys.exit(main())

