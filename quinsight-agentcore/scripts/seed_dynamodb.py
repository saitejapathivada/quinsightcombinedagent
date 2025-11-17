"""
Seed DynamoDB with sample FAQ queries

Run: python scripts/seed_dynamodb.py
"""

import boto3
import json

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('quinstreet_FAQ')

# Sample FAQ questions
sample_faqs = [
    {
        'question_id': 'faq_001',
        'question_text': 'Revenue this month',
        'sql_query': '''
WITH recent_month AS (
    SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month
    FROM quinstreet_finance.quinstreet_financial_data_opt_v4
)
SELECT 
    DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS week_start,
    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinstreet_finance.quinstreet_financial_data_opt_v4
WHERE 
    DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) = (
        SELECT max_month FROM recent_month
    )
GROUP BY 1
ORDER BY 1;
        '''
    },
]

def seed_table():
    """Seed DynamoDB table with sample FAQ questions."""
    print("Seeding DynamoDB table with sample FAQ questions...")
    print(f"Table: {table.table_name}")
    print("")
    
    for faq in sample_faqs:
        try:
            table.put_item(Item=faq)
            print(f"✅ Added: {faq['question_id']} - {faq['question_text']}")
        except Exception as e:
            print(f"❌ Error adding {faq['question_id']}: {str(e)}")
    
    print("")
    print("✅ Seeding complete!")
    print(f"Total FAQs: {len(sample_faqs)}")

if __name__ == '__main__':
    seed_table()

