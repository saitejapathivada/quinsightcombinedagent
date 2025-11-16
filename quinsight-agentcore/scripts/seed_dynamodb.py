"""
Seed DynamoDB with sample FAQ queries

Run: python scripts/seed_dynamodb.py
"""

import boto3
import json

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('quinstreet_query_cache')

# Sample FAQ questions
sample_faqs = [
    {
        'question_id': 'faq_001',
        'question_text': 'What is our total revenue this quarter?',
        'sql_query': '''
            SELECT 
                SUM(revenue) as total_revenue,
                COUNT(*) as transaction_count,
                AVG(revenue) as avg_transaction
            FROM sales
            WHERE date >= CURRENT_DATE - INTERVAL '90 days'
        ''',
        'category': 'revenue',
    },
    {
        'question_id': 'faq_002',
        'question_text': 'Top 10 customers by revenue',
        'sql_query': '''
            SELECT 
                customer_id,
                customer_name,
                SUM(revenue) as total_revenue,
                COUNT(*) as order_count
            FROM sales
            GROUP BY customer_id, customer_name
            ORDER BY total_revenue DESC
            LIMIT 10
        ''',
        'category': 'customers',
    },
    {
        'question_id': 'faq_003',
        'question_text': 'Monthly revenue trend',
        'sql_query': '''
            SELECT 
                DATE_TRUNC('month', date) as month,
                SUM(revenue) as monthly_revenue,
                COUNT(*) as transaction_count
            FROM sales
            WHERE date >= CURRENT_DATE - INTERVAL '12 months'
            GROUP BY DATE_TRUNC('month', date)
            ORDER BY month
        ''',
        'category': 'trends',
    },
    {
        'question_id': 'faq_004',
        'question_text': 'Product performance breakdown',
        'sql_query': '''
            SELECT 
                product_category,
                COUNT(DISTINCT product_id) as product_count,
                SUM(revenue) as category_revenue,
                AVG(revenue) as avg_product_revenue
            FROM sales
            GROUP BY product_category
            ORDER BY category_revenue DESC
        ''',
        'category': 'products',
    },
    {
        'question_id': 'faq_005',
        'question_text': 'Regional sales distribution',
        'sql_query': '''
            SELECT 
                region,
                SUM(revenue) as regional_revenue,
                COUNT(*) as transaction_count,
                AVG(revenue) as avg_transaction
            FROM sales
            GROUP BY region
            ORDER BY regional_revenue DESC
        ''',
        'category': 'geography',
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

