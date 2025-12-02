#!/usr/bin/env python3
"""
Seed Metadata Instructions Table for V2

Copies metadata instructions from V1 table to V2 table.
This is required for the Non-FAQ path to work.

Usage:
    python scripts/seed_metadata_instructions_v2.py
"""

import boto3
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

region = 'us-west-2'
v1_table_name = 'quinstreet_metadata_instructions'
v2_table_name = 'quinstreet_metadata_instructions_v2'

print("=" * 80)
print("Seeding Metadata Instructions Table (V2)")
print("=" * 80)
print()

# Initialize DynamoDB client
dynamodb = boto3.resource('dynamodb', region_name=region)

try:
    # Read from V1 table
    print(f"📖 Reading metadata instructions from V1 table: {v1_table_name}")
    v1_table = dynamodb.Table(v1_table_name)
    
    response = v1_table.get_item(
        Key={'instructions_type': 'default'}
    )
    
    if 'Item' not in response:
        print(f"❌ Error: No metadata instructions found in V1 table")
        print(f"   Table: {v1_table_name}")
        print(f"   Key: instructions_type = 'default'")
        sys.exit(1)
    
    item = response['Item']
    instructions = item.get('Instructions', '')
    
    if not instructions:
        print(f"❌ Error: Instructions field is empty in V1 table")
        sys.exit(1)
    
    print(f"✅ Found metadata instructions (length: {len(instructions)} characters)")
    print()
    
    # Write to V2 table
    print(f"📝 Writing metadata instructions to V2 table: {v2_table_name}")
    v2_table = dynamodb.Table(v2_table_name)
    
    v2_table.put_item(
        Item={
            'instructions_type': 'default',
            'Instructions': instructions
        }
    )
    
    print(f"✅ Successfully seeded V2 metadata instructions table")
    print()
    print("=" * 80)
    print("✅ Complete!")
    print("=" * 80)
    print()
    print("The Non-FAQ path should now work correctly.")
    print("Test with:")
    print("  python scripts/test_non_faq_path.py 'Revenue this month'")
    print()
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

