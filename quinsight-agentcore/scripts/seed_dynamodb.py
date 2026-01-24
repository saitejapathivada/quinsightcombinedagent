"""
Seed DynamoDB with sample FAQ queries

Run: 
    python scripts/seed_dynamodb.py                    # Default: quinstreet_FAQ
    python scripts/seed_dynamodb.py --table-name quinstreet_FAQ_v2  # V2 table
"""

import boto3
import json
import sys
import argparse

# Parse command line arguments
parser = argparse.ArgumentParser(description='Seed DynamoDB FAQ table')
parser.add_argument('--table-name', default='quinstreet_FAQ', help='DynamoDB table name (default: quinstreet_FAQ)')
args = parser.parse_args()

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(args.table_name)

# Sample FAQ questions
sample_faqs = [
    {
        'question_id': 'faq_001',
        'question_text': 'Revenue this month',
        'business_unit': 'Personal Loans',
        'sql_query': '''
SELECT SUM(COALESCE(revenue, 0)) AS revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) = DATE_TRUNC('month', CURRENT_DATE) 

        '''
    },
    {
        'question_id': 'faq_002',
        'question_text': 'Revenue last month',
        'business_unit': 'Personal Loans',
        'sql_query': '''
         
SELECT SUM(COALESCE(revenue, 0)) AS revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) = DATE_TRUNC('month', DATEADD(month, -1, CURRENT_DATE))
        '''
    },
    {
        'question_id': 'faq_003',
        'question_text': 'Revenue this week',
        'business_unit': 'Personal Loans',
        'sql_query': '''
        SELECT SUM(COALESCE(revenue, 0)) AS revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) = DATE_TRUNC('week', CURRENT_DATE)
        '''
    },
    {
        'question_id': 'faq_004',
        'question_text': 'Revenue past 4 weeks',
        'business_unit': 'Personal Loans',
        'sql_query': '''
       SELECT CAST(DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS DATE) AS week, SUM(COALESCE(revenue, 0)) AS revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(week, -4, CURRENT_DATE) GROUP BY DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) ORDER BY week ASC
        '''
    },
    {
        'question_id': 'faq_005',
        'question_text': 'Revenue past 3 months',
        'business_unit': 'Personal Loans',
        'sql_query': '''
        SELECT CAST(DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) AS DATE) AS month, SUM(COALESCE(revenue, 0)) AS revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -3, CURRENT_DATE) GROUP BY DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) ORDER BY month ASC
 
        '''
    },
    {
        'question_id': 'faq_006',
        'question_text': 'Show inquiries, revenue and RPI for past 13 months',
        'business_unit': 'Personal Loans',
        'sql_query': '''
        SELECT CAST(DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) AS DATE) AS month, SUM(COALESCE(true_inquiry, 0)) AS inquiries, SUM(COALESCE(revenue, 0)) AS revenue, SUM(COALESCE(revenue, 0)) / NULLIF(SUM(COALESCE(true_inquiry, 0)), 0) AS rpi FROM quinsight.bt_pl_summary_13mo_ctas WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -13, CURRENT_DATE) GROUP BY DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) ORDER BY month ASC
        '''
    },
    {
        'question_id': 'faq_007',
        'question_text': 'Top 5 clients by Revenue (last 3 months)',
        'business_unit': 'Personal Loans',
        'sql_query': '''
        SELECT be_lead_buyer_name, SUM(COALESCE(revenue, 0)) AS revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE COALESCE(be_conversion_created_date, traffic_day) >= DATEADD(month, -3, CURRENT_DATE) GROUP BY 1 HAVING SUM(COALESCE(revenue, 0)) > 0 ORDER BY 2 DESC LIMIT 5

        '''
    },
    {
        'question_id': 'faq_008',
        'question_text': 'Top 5 publishers by Media Margin$',
        'business_unit': 'Personal Loans',
        'sql_query': '''
        SELECT ld_publisher, SUM(COALESCE(revenue, 0)) AS revenue, SUM(COALESCE(ld_commission, 0)) + SUM(COALESCE(quad_cpc_commission, 0)) AS media_cost, SUM(COALESCE(revenue, 0)) - (SUM(COALESCE(ld_commission, 0)) + SUM(COALESCE(quad_cpc_commission, 0))) AS media_margin FROM quinsight.bt_pl_summary_13mo_ctas GROUP BY 1 HAVING SUM(COALESCE(revenue, 0)) - (SUM(COALESCE(ld_commission, 0)) + SUM(COALESCE(quad_cpc_commission, 0))) > 0 ORDER BY 4 DESC LIMIT 5 
 
        '''
    },
]
def update_existing_rows():
    """Update existing rows to add 'business_unit' column if missing."""
    print("Updating existing rows to add 'business_unit' column...")
    print(f"Table: {table.table_name}")
    print("")
    
    updated_count = 0
    skipped_count = 0
    
    try:
        # Scan all items in the table
        response = table.scan()
        items = response.get('Items', [])
        
        while True:
            for item in items:
                question_id = item.get('question_id')
                
                # Check if business_unit already exists
                if 'business_unit' in item:
                    print(f"[SKIP] {question_id} already has business_unit: {item.get('business_unit')}")
                    skipped_count += 1
                    continue
                
                # Update item to add business_unit
                try:
                    table.update_item(
                        Key={'question_id': question_id},
                        UpdateExpression='SET business_unit = :bu',
                        ExpressionAttributeValues={':bu': 'Personal Loans'}
                    )
                    print(f"[UPDATE] {question_id} - Added business_unit: Personal Loans")
                    updated_count += 1
                except Exception as e:
                    print(f"[ERROR] Error updating {question_id}: {str(e)}")
            
            # Check if there are more items to scan
            if 'LastEvaluatedKey' in response:
                response = table.scan(ExclusiveStartKey=response['LastEvaluatedKey'])
                items = response.get('Items', [])
            else:
                break
        
        print("")
        print(f"[SUCCESS] Update complete!")
        print(f"  Updated: {updated_count} rows")
        print(f"  Skipped: {skipped_count} rows (already had business_unit)")
        
    except Exception as e:
        print(f"[ERROR] Error scanning table: {str(e)}")

def seed_table():
    """Seed DynamoDB table with sample FAQ questions."""
    print("Seeding DynamoDB table with sample FAQ questions...")
    print(f"Table: {table.table_name}")
    print("")
    
    for faq in sample_faqs:
        try:
            table.put_item(Item=faq)
            print(f"[SUCCESS] Added: {faq['question_id']} - {faq['question_text']}")
        except Exception as e:
            print(f"[ERROR] Error adding {faq['question_id']}: {str(e)}")
    
    print("")
    print("[SUCCESS] Seeding complete!")
    print(f"Total FAQs: {len(sample_faqs)}")

if __name__ == '__main__':
    # First, update existing rows to add business_unit column
    update_existing_rows()
    print("")
    print("=" * 80)
    print("")
    # Then seed new items (or update existing ones)
    seed_table()

