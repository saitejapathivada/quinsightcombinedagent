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
    {
        'question_id': 'faq_002',
        'question_text': 'Revenue last month',
        'sql_query': '''
        WITH last_month AS (
    SELECT DATE_TRUNC('month', DATEADD(month, -1, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as last_month
    FROM quinstreet_finance.quinstreet_financial_data_opt_v4
)
SELECT 
    DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) as week_start,
    SUM(COALESCE(revenue,0)) as revenue
FROM quinstreet_finance.quinstreet_financial_data_opt_v4
WHERE COALESCE(be_conversion_created_date,traffic_day) >= (SELECT last_month FROM last_month)
AND COALESCE(be_conversion_created_date,traffic_day) < DATEADD(month, 1, (SELECT last_month FROM last_month))
GROUP BY 1
ORDER BY 1;
        '''
    },
    {
        'question_id': 'faq_003',
        'question_text': 'Revenue this week',
        'sql_query': '''
        WITH recent_date AS (
    SELECT DATE_TRUNC('week', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_week
    FROM quinstreet_finance.quinstreet_financial_data_opt_v4
)
SELECT 
    DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) as week,
    SUM(COALESCE(revenue,0)) as revenue
FROM quinstreet_finance.quinstreet_financial_data_opt_v4
WHERE DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) = (SELECT max_week FROM recent_date)
GROUP BY 1
ORDER BY 1;
        '''
    },
    {
        'question_id': 'faq_004',
        'question_text': 'Revenue past 4 weeks',
        'sql_query': '''
        WITH date_range AS (
    SELECT 
        DATE_TRUNC('week', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_week,
        DATE_TRUNC('week', DATEADD(week, -3, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_week
    FROM quinstreet_finance.quinstreet_financial_data_opt_v4
)
SELECT 
    DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) as week,
    SUM(COALESCE(revenue,0)) as revenue
FROM quinstreet_finance.quinstreet_financial_data_opt_v4
WHERE DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN 
    (SELECT min_week FROM date_range) AND 
    (SELECT max_week FROM date_range)
GROUP BY 1
ORDER BY 1;
        '''
    },
    {
        'question_id': 'faq_005',
        'question_text': 'Revenue past 3 months',
        'sql_query': '''
        WITH last_3_months AS (
    SELECT DATE_TRUNC('month', DATEADD(month, -3, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as start_date
    FROM quinstreet_finance.quinstreet_financial_data_opt_v4
)
SELECT 
    DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) as month,
    SUM(COALESCE(revenue,0)) as revenue
FROM quinstreet_finance.quinstreet_financial_data_opt_v4
WHERE COALESCE(be_conversion_created_date,traffic_day) >= (SELECT start_date FROM last_3_months)
AND COALESCE(be_conversion_created_date,traffic_day) < DATEADD(month, 3, (SELECT start_date FROM last_3_months))
GROUP BY 1
ORDER BY 1;
        '''
    },
    {
        'question_id': 'faq_006',
        'question_text': 'Show inquiries, revenue and RPI for past 13 months',
        'sql_query': '''
        WITH date_range AS (
    SELECT 
        DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_month,
        DATE_TRUNC('month', DATEADD(month, -12, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_month
    FROM quinstreet_finance.quinstreet_financial_data_opt_v4
)
SELECT 
    DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) as month,
    SUM(COALESCE(true_inquiry,0)) as inquiries,
    SUM(COALESCE(revenue,0)) as revenue,
    SUM(COALESCE(revenue,0)) / NULLIF(SUM(COALESCE(true_inquiry,0)), 0) as rpi
FROM quinstreet_finance.quinstreet_financial_data_opt_v4
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN 
    (SELECT min_month FROM date_range) AND 
    (SELECT max_month FROM date_range)
GROUP BY 1
ORDER BY 1;
        '''
    },
    {
        'question_id': 'faq_007',
        'question_text': 'Top 5 clients by Revenue (last 3 months)',
        'sql_query': '''
WITH date_range AS (
    SELECT 
        DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_month,
        DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_month
    FROM quinstreet_finance.quinstreet_financial_data_opt_v4
)
SELECT 
    CASE 
        WHEN ld_vendor_name = 'AmOne' THEN be_lead_buyer_name
        WHEN ld_vendor_name ILIKE '%Guide%' THEN be_lead_buyer_name
        WHEN ld_vendor_name IS NULL OR ld_vendor_key IS NULL THEN be_lead_buyer_name
        ELSE ld_vendor_name 
    END AS vendor_derived,
    SUM(COALESCE(revenue,0)) as revenue
FROM quinstreet_finance.quinstreet_financial_data_opt_v4
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN 
    (SELECT min_month FROM date_range) AND 
    (SELECT max_month FROM date_range)
GROUP BY 1
HAVING SUM(COALESCE(revenue,0)) > 0
ORDER BY 2 DESC
LIMIT 5;
        '''
    },
    {
        'question_id': 'faq_008',
        'question_text': 'Top 5 publishers by Media Margin$',
        'sql_query': '''
        WITH date_range AS (
    SELECT 
        DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_month,
        DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_month
    FROM quinstreet_finance.quinstreet_financial_data_opt_v4
)
SELECT 
    p.ld_publisher,
    SUM(COALESCE(f.revenue,0)) as revenue,
    SUM(COALESCE(f.ppc_cost,0) + COALESCE(f.quad_cpc_commission,0) + COALESCE(f.ld_commission,0)) as media_cost,
    SUM(COALESCE(f.revenue,0)) - SUM(COALESCE(f.ppc_cost,0) + COALESCE(f.quad_cpc_commission,0) + COALESCE(f.ld_commission,0)) as media_margin
FROM quinstreet_finance.quinstreet_financial_data_opt_v4 f
JOIN dev.quinstreet_finance.quinstreet_publisher_data p ON f.ld_publisher = p.ld_publisher
WHERE DATE_TRUNC('month', COALESCE(f.be_conversion_created_date,f.traffic_day)) BETWEEN 
    (SELECT min_month FROM date_range) AND 
    (SELECT max_month FROM date_range)
GROUP BY 1
HAVING SUM(COALESCE(f.revenue,0)) - SUM(COALESCE(f.ppc_cost,0) + COALESCE(f.quad_cpc_commission,0) + COALESCE(f.ld_commission,0)) > 0
ORDER BY 4 DESC
LIMIT 5;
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

