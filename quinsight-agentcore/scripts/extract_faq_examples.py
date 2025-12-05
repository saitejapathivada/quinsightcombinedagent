#!/usr/bin/env python3
"""
Extract FAQ Examples for Few-Shot Learning

This script extracts FAQ questions and SQL queries from DynamoDB and formats them
as few-shot examples for the QueryExec agent.

Usage:
    python scripts/extract_faq_examples.py                    # Print to console
    python scripts/extract_faq_examples.py --output file.md   # Save to file
    python scripts/extract_faq_examples.py --format short     # Compact format
"""

import boto3
import json
import argparse
from decimal import Decimal


class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return int(obj) if obj % 1 == 0 else float(obj)
        return super(DecimalEncoder, self).default(obj)


def get_faq_items(table_name='quinstreet_FAQ', region='us-west-2'):
    """Fetch all FAQ items from DynamoDB."""
    dynamodb = boto3.resource('dynamodb', region_name=region)
    table = dynamodb.Table(table_name)
    
    response = table.scan()
    items = response['Items']
    items.sort(key=lambda x: x.get('question_id', ''))
    
    return items


def clean_sql(sql_query):
    """Clean up SQL query formatting."""
    # Remove leading/trailing whitespace
    sql = sql_query.strip()
    # Remove schema prefix if present
    sql = sql.replace('quinsight.', '')
    return sql


def format_example(item, index, format_type='full'):
    """Format a single FAQ item as a few-shot example."""
    question_id = item.get('question_id', 'N/A')
    question_text = item.get('question_text', 'N/A')
    sql_query = item.get('sql_query', 'N/A')
    
    if sql_query != 'N/A':
        sql_query = clean_sql(sql_query)
    
    if format_type == 'short':
        return f"""## Example {index}: {question_text}

**Question:** {question_text}

**SQL:**
```sql
{sql_query}
```
"""
    else:
        return f"""## Example {index}: {question_text} ({question_id})

**User Question:**
```
{question_text}
```

**Generated SQL:**
```sql
{sql_query}
```

**Key Patterns:**
- Data-aware date handling (uses MAX from data, not CURRENT_DATE)
- COALESCE on all aggregations and date columns
- CTE for date range calculation
- Proper GROUP BY and ORDER BY

---
"""


def main():
    parser = argparse.ArgumentParser(description="Extract FAQ examples for few-shot learning")
    parser.add_argument('--output', '-o', help='Output file path')
    parser.add_argument('--format', choices=['full', 'short'], default='full', 
                       help='Format type (full or short)')
    parser.add_argument('--table', default='quinstreet_FAQ', 
                       help='DynamoDB table name')
    parser.add_argument('--region', default='us-west-2', 
                       help='AWS region')
    
    args = parser.parse_args()
    
    print(f"Fetching FAQ items from {args.table} in {args.region}...")
    items = get_faq_items(table_name=args.table, region=args.region)
    print(f"Found {len(items)} FAQ items\n")
    
    # Generate output
    output = []
    output.append("# SQL Generation Few-Shot Examples (From Production FAQs)\n")
    output.append("These examples are extracted from actual FAQ queries in DynamoDB.\n")
    output.append("They demonstrate proven SQL patterns that work in production.\n\n")
    
    for i, item in enumerate(items, 1):
        output.append(format_example(item, i, args.format))
    
    # Add key patterns summary
    output.append("\n## Key Patterns to Follow\n\n")
    output.append("1. **Data-Aware Dates**: Use MAX from data, not CURRENT_DATE\n")
    output.append("2. **COALESCE Everything**: Dates and aggregations\n")
    output.append("3. **NULLIF for Division**: Prevent divide by zero\n")
    output.append("4. **No Schema Prefix**: Use table name only\n")
    output.append("5. **CTE for Ranges**: Use WITH clause for date ranges\n")
    output.append("6. **Numeric GROUP BY**: Use positional references (GROUP BY 1)\n")
    output.append("7. **HAVING for Aggregates**: Not WHERE\n")
    output.append("8. **LIMIT for Top N**: Only when user asks for 'Top N'\n\n")
    
    full_output = ''.join(output)
    
    # Output
    if args.output:
        with open(args.output, 'w') as f:
            f.write(full_output)
        print(f"✅ Wrote {len(items)} examples to: {args.output}")
    else:
        print(full_output)
    
    print(f"\n{'='*80}")
    print(f"Extracted {len(items)} FAQ examples")
    print(f"{'='*80}")
    print("\nTo add to QueryExec few-shots:")
    print("  1. Review the examples above")
    print("  2. Decide: replace, merge, or append to prompts/queryexec/fewshots.md")
    print("  3. Redeploy: cd cdk && cdk deploy --all")


if __name__ == "__main__":
    main()

