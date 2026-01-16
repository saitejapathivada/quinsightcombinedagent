"""
Seed DynamoDB with metadata instructions

This script seeds the metadata_instructions DynamoDB table with domain-specific
instructions that the metadata agent uses to generate grounding payloads.

Usage:
    # Seed all instruction types (default behavior)
    python scripts/seed_metadata_instructions.py
    
    # Seed single instruction type
    python scripts/seed_metadata_instructions.py --file credit_metadata_instructions.md --instructions-type "Credit"
    
    # Using environment variables
    METADATA_FILE=credit_metadata_instructions.md INSTRUCTIONS_TYPE=Credit python scripts/seed_metadata_instructions.py
"""

import boto3
import json
import sys
import os
import argparse
from pathlib import Path

# Define all instruction type mappings (filename, instructions_type)
INSTRUCTION_MAPPINGS = [
    ("personalloan_metadata_instructions.md", "Personal Loans"),
    ("credit_metadata_instructions.md", "Credit")
]

# Parse command-line arguments
parser = argparse.ArgumentParser(
    description='Seed DynamoDB with metadata instructions')
parser.add_argument(
    '--file',
    type=str,
    default=None,
    help='Metadata instructions file name (if not provided, seeds all instruction types)'
)
parser.add_argument(
    '--instructions-type',
    type=str,
    default=None,
    help='Instructions type for DynamoDB partition key (required if --file is provided)'
)
args = parser.parse_args()

# Check if arguments were explicitly provided (for single-file mode)
# Check both command-line args and environment variables
env_file = os.getenv('METADATA_FILE')
env_type = os.getenv('INSTRUCTIONS_TYPE')
single_file_mode = args.file is not None or args.instructions_type is not None or env_file is not None or env_type is not None

# If single-file mode, use provided values or environment variables
if single_file_mode:
    metadata_filename = args.file or env_file or INSTRUCTION_MAPPINGS[0][0]
    instructions_type = args.instructions_type or env_type or INSTRUCTION_MAPPINGS[0][1]
else:
    # Batch mode - will be handled later
    metadata_filename = None
    instructions_type = None

# Use correct table name and region
table_name = os.getenv('METADATA_TABLE_NAME',
                       'quinstreet_metadata_instructions_V2')
region = os.getenv('AWS_REGION', os.getenv('AWS_DEFAULT_REGION', 'us-west-2'))

dynamodb = boto3.resource('dynamodb', region_name=region)
table = dynamodb.Table(table_name)


def find_instructions_file(metadata_filename):
    """Find the instructions file in multiple possible locations."""
    # Extract filename from provided file path
    if '/' in metadata_filename or '\\' in metadata_filename:
        # If full path provided, extract just the filename
        metadata_filename = os.path.basename(metadata_filename)

    # Try multiple paths to support both local development and Docker deployment
    possible_paths = [
        Path(__file__).parent.parent / 'prompts' / 'metadata' /
        metadata_filename,  # Relative to scripts/
        # Docker container path
        Path(f'/app/prompts/metadata/{metadata_filename}'),
        # Current working directory
        Path(f'prompts/metadata/{metadata_filename}'),
    ]

    for path in possible_paths:
        if path.exists() and path.is_file():
            return path

    return None


def seed_instructions(metadata_filename, instructions_type):
    """Seed a single metadata instruction type into DynamoDB."""
    try:
        # Find the instructions file
        instructions_file = find_instructions_file(metadata_filename)

        if not instructions_file:
            print(
                f"ERROR: Instructions file not found for: {metadata_filename}")
            possible_paths = [
                Path(__file__).parent.parent / 'prompts' /
                'metadata' / metadata_filename,
                Path(f'/app/prompts/metadata/{metadata_filename}'),
                Path(f'prompts/metadata/{metadata_filename}'),
            ]
            print(f"  Searched in:")
            for path in possible_paths:
                print(f"    - {path}")
            return False

        # Read instructions from file
        with open(instructions_file, 'r', encoding='utf-8') as f:
            instructions_content = f.read()

        # Create instructions item for DynamoDB
        sample_instructions = {
            'instructions_type': instructions_type,
            'Instructions': instructions_content
        }

        print(f"Seeding: {instructions_type}")
        print(f"  File: {instructions_file}")
        print(f"  Length: {len(instructions_content)} characters")

        # Put item in DynamoDB
        table.put_item(Item=sample_instructions)

        print(f"  ✓ Successfully seeded")
        print("")

        return True

    except Exception as e:
        print(f"  ✗ Error seeding {instructions_type}: {e}")
        import traceback
        traceback.print_exc()
        print("")
        return False


def seed_all_instructions():
    """Seed all instruction types defined in INSTRUCTION_MAPPINGS."""
    print(f"Table: {table_name}")
    print(f"Region: {region}")
    print(f"Seeding {len(INSTRUCTION_MAPPINGS)} instruction type(s)")
    print("")

    results = []
    for metadata_filename, instructions_type in INSTRUCTION_MAPPINGS:
        success = seed_instructions(metadata_filename, instructions_type)
        results.append((instructions_type, success))

    return results


if __name__ == "__main__":
    print("=" * 80)
    print("Seed Metadata Instructions")
    print("=" * 80)
    print("")

    if single_file_mode:
        # Single file mode - seed only the specified file
        success = seed_instructions(metadata_filename, instructions_type)

        if success:
            print("Seeding complete!")
            print("")
            print("You can verify by running:")
            print(
                f"  aws dynamodb get-item --table-name {table_name} --key '{{\"instructions_type\": {{\"S\": \"{instructions_type}\"}}}}' --region {region}")
            sys.exit(0)
        else:
            print("Seeding failed!")
            sys.exit(1)
    else:
        # Batch mode - seed all instruction types
        results = seed_all_instructions()

        # Summary
        successful = [r[0] for r in results if r[1]]
        failed = [r[0] for r in results if not r[1]]

        print("=" * 80)
        print("Seeding Summary")
        print("=" * 80)
        print(f"Total: {len(results)}")
        print(f"Successful: {len(successful)}")
        if successful:
            for inst_type in successful:
                print(f"  ✓ {inst_type}")
        print(f"Failed: {len(failed)}")
        if failed:
            for inst_type in failed:
                print(f"  ✗ {inst_type}")
        print("")

        if failed:
            print("Some instruction types failed to seed. Check errors above.")
            sys.exit(1)
        else:
            print("All instruction types seeded successfully!")
            print("")
            print("You can verify by running:")
            for inst_type in successful:
                print(
                    f"  aws dynamodb get-item --table-name {table_name} --key '{{\"instructions_type\": {{\"S\": \"{inst_type}\"}}}}' --region {region}")
            sys.exit(0)
