#!/usr/bin/env python3
"""
View Grounding Payload Script

This script calls the metadata agent directly to view the grounding payload
without modifying any existing code. It's for testing/debugging purposes only.

Usage:
    python scripts/view_grounding_payload.py "Your question here"
    python scripts/view_grounding_payload.py "Revenue this month" --verbose
"""

import sys
import json
from pathlib import Path

# Add parent directory to path to import agents
sys.path.insert(0, str(Path(__file__).parent.parent))

# Color codes
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_error(text):
    print(f"{Colors.FAIL}✗ {text}{Colors.ENDC}")

def print_success(text):
    print(f"{Colors.OKGREEN}✓ {text}{Colors.ENDC}")

def print_info(text):
    print(f"{Colors.OKCYAN}ℹ {text}{Colors.ENDC}")

# Parse arguments
verbose = '--verbose' in sys.argv or '-v' in sys.argv
args = [arg for arg in sys.argv[1:] if arg not in ['--verbose', '-v']]

if len(args) < 1:
    print_error("No question provided!")
    print(f"\n{Colors.BOLD}Usage:{Colors.ENDC}")
    print(f"  python {sys.argv[0]} \"Your question\" [--verbose]")
    print(f"\n{Colors.BOLD}Examples:{Colors.ENDC}")
    print(f"  python {sys.argv[0]} \"Revenue this month\"")
    print(f"  python {sys.argv[0]} \"Show inquiries, revenue and RPI for past 13 months\" --verbose")
    sys.exit(1)

question = ' '.join(args)

# Print header
print(f"{Colors.HEADER}{Colors.BOLD}")
print("=" * 80)
print("VIEW GROUNDING PAYLOAD")
print("=" * 80)
print(Colors.ENDC)
print_info(f"Question: {Colors.BOLD}{question}{Colors.ENDC}")

try:
    # Import metadata agent tool
    from agents.metadata import metadata_agent_tool
    
    print_info("Calling metadata agent to generate grounding payload...")
    
    # Call metadata agent
    instructions_type = "default"
    grounding_payload_json = metadata_agent_tool(question, instructions_type=instructions_type)
    
    # Parse the JSON response
    grounding_payload = json.loads(grounding_payload_json)
    
    print_success("Grounding payload generated successfully!")
    
    # Display grounding payload
    print(f"\n{Colors.BOLD}{Colors.OKCYAN}{'='*80}")
    print(f"GROUNDING PAYLOAD")
    print(f"{'='*80}{Colors.ENDC}")
    
    if isinstance(grounding_payload, dict):
        print(f"\n{Colors.BOLD}Tables:{Colors.ENDC}")
        tables = grounding_payload.get('tables', [])
        if tables:
            for table in tables:
                print(f"  - {table}")
        else:
            print("  (none)")
        
        print(f"\n{Colors.BOLD}Columns:{Colors.ENDC}")
        columns = grounding_payload.get('columns', [])
        if columns:
            for col in columns[:30]:  # Show first 30 columns
                print(f"  - {col}")
            if len(columns) > 30:
                print(f"  ... and {len(columns) - 30} more columns")
        else:
            print("  (none)")
        
        print(f"\n{Colors.BOLD}Filters:{Colors.ENDC}")
        filters = grounding_payload.get('filters', [])
        if filters:
            for i, filter_item in enumerate(filters[:10], 1):  # Show first 10 filters
                print(f"  {i}. {json.dumps(filter_item, indent=4)}")
            if len(filters) > 10:
                print(f"  ... and {len(filters) - 10} more filters")
        else:
            print("  (none)")
        
        print(f"\n{Colors.BOLD}Aggregations:{Colors.ENDC}")
        aggregations = grounding_payload.get('aggregations', [])
        if aggregations:
            for i, agg in enumerate(aggregations[:10], 1):  # Show first 10 aggregations
                print(f"  {i}. {json.dumps(agg, indent=4)}")
            if len(aggregations) > 10:
                print(f"  ... and {len(aggregations) - 10} more aggregations")
        else:
            print("  (none)")
        
        print(f"\n{Colors.BOLD}Group By:{Colors.ENDC}")
        group_by = grounding_payload.get('group_by', [])
        if group_by:
            print(f"  {', '.join(group_by)}")
        else:
            print("  (none)")
        
        print(f"\n{Colors.BOLD}Order By:{Colors.ENDC}")
        order_by = grounding_payload.get('order_by', [])
        if order_by:
            for i, order in enumerate(order_by[:10], 1):  # Show first 10 order by clauses
                print(f"  {i}. {json.dumps(order, indent=4)}")
            if len(order_by) > 10:
                print(f"  ... and {len(order_by) - 10} more order by clauses")
        else:
            print("  (none)")
        
        print(f"\n{Colors.BOLD}Joins:{Colors.ENDC}")
        joins = grounding_payload.get('joins', [])
        if joins:
            for i, join in enumerate(joins[:10], 1):  # Show first 10 joins
                print(f"  {i}. {json.dumps(join, indent=4)}")
            if len(joins) > 10:
                print(f"  ... and {len(joins) - 10} more joins")
        else:
            print("  (none)")
        
        print(f"\n{Colors.BOLD}Formulas:{Colors.ENDC}")
        formulas = grounding_payload.get('formulas', [])
        if formulas:
            for i, formula in enumerate(formulas[:10], 1):  # Show first 10 formulas
                print(f"  {i}. {json.dumps(formula, indent=4)}")
            if len(formulas) > 10:
                print(f"  ... and {len(formulas) - 10} more formulas")
        else:
            print("  (none)")
        
        if 'limit' in grounding_payload:
            print(f"\n{Colors.BOLD}Limit:{Colors.ENDC} {grounding_payload.get('limit')}")
        
        if 'having' in grounding_payload:
            having = grounding_payload.get('having', [])
            if having:
                print(f"\n{Colors.BOLD}Having:{Colors.ENDC}")
                for i, having_clause in enumerate(having[:10], 1):
                    print(f"  {i}. {json.dumps(having_clause, indent=4)}")
                if len(having) > 10:
                    print(f"  ... and {len(having) - 10} more having clauses")
        
        print(f"\n{Colors.BOLD}Full Grounding Payload JSON:{Colors.ENDC}")
        print(json.dumps(grounding_payload, indent=2))
    else:
        print(f"\n{Colors.WARNING}Grounding payload is not a dictionary:{Colors.ENDC}")
        print(f"  Type: {type(grounding_payload)}")
        print(f"  Value: {str(grounding_payload)[:500]}")
    
    print(f"\n{Colors.OKGREEN}✓ Complete!{Colors.ENDC}\n")
    
except ImportError as e:
    print_error(f"Failed to import metadata agent: {e}")
    print("Make sure you're running from the project root directory")
    sys.exit(1)
except json.JSONDecodeError as e:
    print_error(f"Failed to parse grounding payload JSON: {e}")
    print(f"\nRaw response: {grounding_payload_json[:500]}")
    sys.exit(1)
except Exception as e:
    print_error(f"Error: {e}")
    import traceback
    if verbose:
        traceback.print_exc()
    sys.exit(1)

