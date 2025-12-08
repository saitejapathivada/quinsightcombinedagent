"""
Seed DynamoDB with role-to-group mappings for Azure AD authorization

This script populates the quinstreet_role_mappings table with mappings between
Business Unit roles and Azure AD group IDs.

Run: 
    python scripts/seed_role_mappings.py
    python scripts/seed_role_mappings.py --table-name quinstreet_role_mappings
    python scripts/seed_role_mappings.py --table-name quinstreet_role_mappings --update  # Update existing mappings
"""

import boto3
import json
import sys
import argparse
from botocore.exceptions import ClientError

# Parse command line arguments
parser = argparse.ArgumentParser(description='Seed DynamoDB role mapping table')
parser.add_argument('--table-name', default='quinstreet_role_mappings', 
                    help='DynamoDB table name (default: quinstreet_role_mappings)')
parser.add_argument('--update', action='store_true',
                    help='Update existing mappings (default: skip if exists)')
args = parser.parse_args()

dynamodb = boto3.resource('dynamodb', region_name='us-west-2')
table = dynamodb.Table(args.table_name)

# Role-to-group mappings for Business Units
# These group IDs are from Azure AD and match the 'groups' claim in JWT tokens
sample_role_mappings = [
    {
        'role_name': 'Credit',
        'group_ids': [
            '6f329466-245e-4413-aa43-74704bc7febe',  # Credit BU Azure AD group ID
        ]
    },
    {
        'role_name': 'Personal Loans',
        'group_ids': [
            'aaf1fb91-2ec7-486a-b1c9-7d87840c908b',  # Personal Loans BU Azure AD group ID
        ]
    },
    # Add more role mappings as needed
    # {
    #     'role_name': 'Other BU',
    #     'group_ids': ['<group-id-1>', '<group-id-2>']
    # },
]

def seed_role_mappings():
    """Seed the role mapping table with sample data."""
    print(f"Seeding role mappings to table: {args.table_name}")
    print(f"Update mode: {args.update}")
    print()
    
    success_count = 0
    skip_count = 0
    error_count = 0
    
    for mapping in sample_role_mappings:
        role_name = mapping['role_name']
        group_ids = mapping['group_ids']
        
        try:
            # Check if item already exists
            if not args.update:
                try:
                    response = table.get_item(Key={'role_name': role_name})
                    if 'Item' in response:
                        print(f"⏭️  Skipping {role_name} (already exists, use --update to overwrite)")
                        skip_count += 1
                        continue
                except ClientError as e:
                    if e.response['Error']['Code'] != 'ResourceNotFoundException':
                        raise
            
            # Put item
            table.put_item(
                Item={
                    'role_name': role_name,
                    'group_ids': group_ids,  # DynamoDB will store as list
                }
            )
            print(f"✅ Added/Updated: {role_name} -> {len(group_ids)} group(s)")
            print(f"   Groups: {', '.join(group_ids)}")
            success_count += 1
            
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == 'ResourceNotFoundException':
                print(f"❌ Error: Table {args.table_name} does not exist. Please create it first.")
                print(f"   You can create it via CDK deployment or manually in AWS Console.")
                error_count += 1
                break
            else:
                print(f"❌ Error adding {role_name}: {e}")
                error_count += 1
        except Exception as e:
            print(f"❌ Unexpected error adding {role_name}: {e}")
            error_count += 1
    
    print()
    print("=" * 60)
    print(f"Summary:")
    print(f"  ✅ Success: {success_count}")
    print(f"  ⏭️  Skipped: {skip_count}")
    print(f"  ❌ Errors: {error_count}")
    print("=" * 60)
    
    if error_count > 0:
        sys.exit(1)

def verify_mappings():
    """Verify the mappings by scanning the table."""
    print()
    print("Verifying mappings in table...")
    print()
    
    try:
        response = table.scan()
        items = response.get('Items', [])
        
        if not items:
            print("⚠️  No mappings found in table")
            return
        
        print(f"Found {len(items)} role mapping(s):")
        print()
        for item in items:
            role_name = item.get('role_name')
            group_ids = item.get('group_ids', [])
            print(f"  {role_name}:")
            if isinstance(group_ids, list):
                for group_id in group_ids:
                    print(f"    - {group_id}")
            else:
                print(f"    - {group_ids}")
            print()
            
    except ClientError as e:
        print(f"❌ Error verifying mappings: {e}")

if __name__ == '__main__':
    print("=" * 60)
    print("Role Mapping Seeder")
    print("=" * 60)
    print()
    
    # Verify table exists
    try:
        table.load()
        print(f"✓ Table {args.table_name} exists")
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceNotFoundException':
            print(f"❌ Table {args.table_name} does not exist!")
            print(f"   Please deploy the CDK stack first to create the table.")
            sys.exit(1)
        else:
            print(f"❌ Error accessing table: {e}")
            sys.exit(1)
    
    print()
    
    # Seed mappings
    seed_role_mappings()
    
    # Verify
    verify_mappings()
    
    print()
    print("=" * 60)
    print("Next steps:")
    print("1. Verify the group IDs match your Azure AD groups")
    print("2. Update group IDs in this script if needed")
    print("3. Re-run with --update flag to update mappings")
    print("=" * 60)

