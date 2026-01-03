"""
Seed DynamoDB with metadata instructions

This script seeds the metadata_instructions DynamoDB table with domain-specific
instructions that the metadata agent uses to generate grounding payloads.

Run: python scripts/seed_metadata_instructions.py
"""

import boto3
import json
import sys
import os
from pathlib import Path

# Use correct table name and region
table_name = os.getenv('METADATA_TABLE_NAME', 'quinstreet_metadata_instructions_V2')
region = os.getenv('AWS_REGION', os.getenv('AWS_DEFAULT_REGION', 'us-west-2'))

dynamodb = boto3.resource('dynamodb', region_name=region)
table = dynamodb.Table(table_name)

# Load instructions from prompts/metadata/pl_metadata_instructions.md file
# Try multiple paths to support both local development and Docker deployment
instructions_file = None
possible_paths = [
    Path(__file__).parent.parent / 'prompts' / 'metadata' / 'pl_metadata_instructions.md',  # Relative to scripts/
    Path('/app/prompts/metadata/pl_metadata_instructions.md'),  # Docker container path
    Path('prompts/metadata/pl_metadata_instructions.md'),  # Current working directory
]

for path in possible_paths:
    if path.exists() and path.is_file():
        instructions_file = path
        break

if not instructions_file:
    print(f"ERROR: Instructions file not found in any of these locations:")
    for path in possible_paths:
        print(f"  - {path}")
    print("Please ensure pl_metadata_instructions.md exists in prompts/metadata/ directory.")
    sys.exit(1)

# Read instructions from file
with open(instructions_file, 'r', encoding='utf-8') as f:
    instructions_content = f.read()

# Sample metadata instructions for Personal Loans
# Instructions type: 'default' for MVP, will be role-based later via JWT
sample_instructions = {
    'instructions_type': 'Personal Loans',
    'Instructions': instructions_content
}

def seed_instructions():
    """Seed metadata instructions into DynamoDB."""
    try:
        print(f"Table: {table_name}")
        print(f"Region: {region}")
        print(f"Seeding metadata instructions for type: {sample_instructions['instructions_type']}")
        print(f"Instructions loaded from: {instructions_file}")
        print(f"Instructions length: {len(instructions_content)} characters")
        print("")
        
        # Put item in DynamoDB
        table.put_item(Item=sample_instructions)
        
        print(f"Successfully seeded metadata instructions")
        print(f"Instructions type: {sample_instructions['instructions_type']}")
        print("")
        
        return True
        
    except Exception as e:
        print(f"Error seeding metadata instructions: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("=" * 80)
    print("Seed Metadata Instructions")
    print("=" * 80)
    print("")
    
    success = seed_instructions()
    
    if success:
        print("Seeding complete!")
        print("")
        print("You can verify by running:")
        print(f"  aws dynamodb get-item --table-name {table_name} --key '{{\"instructions_type\": {{\"S\": \"Personal Loans\"}}}}' --region {region}")
        sys.exit(0)
    else:
        print("")
        print("Seeding failed!")
        sys.exit(1)
