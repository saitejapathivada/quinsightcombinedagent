'''FAQ Path Lambda Handler - Fetches FAQ SQL template from DynamoDB and returns it.'''
import json
import boto3
import os

# Initialize AWS clients
dynamodb = boto3.resource('dynamodb')

# DynamoDB table
faq_table_name = os.getenv('FAQ_TABLE', 'quinstreet_query_cache')
faq_table = dynamodb.Table(faq_table_name)


def lambda_handler(event, context):
    """
    Fetches SQL query from DynamoDB, substitutes user params, returns SQL.
    """
    try:
        # Parse request body
        body = json.loads(event.get('body', '{}') or '{}')
        question_id = body.get('question_id')
        user_params = body.get('user_params', {})
        
        if not question_id:
            return respond(400, {"error": "Missing question_id"})
        
        # Get SQL query from DynamoDB
        dynamodb_response = faq_table.get_item(Key={'question_id': str(question_id)})
        
        if 'Item' not in dynamodb_response:
            return respond(404, {"error": "Question not found"})
        
        sql_query = dynamodb_response['Item'].get('sql_query')
        
        if not sql_query:
            return respond(404, {"error": "SQL query not found"})
        
        # Process SQL template with user parameters
        final_sql_query = process_sql_template(sql_query, user_params)
        print(f"Retrieved SQL query: {final_sql_query}")
        
        # Return SQL template for clients to execute via Redshift endpoint
        return respond(200, {
            "question_id": question_id,
            "sql_query": final_sql_query
        })
        
    except json.JSONDecodeError:
        return respond(400, {"error": "Invalid JSON"})
    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        print(traceback.format_exc())
        return respond(500, {"error": str(e)})


def process_sql_template(sql_template, user_params):
    """Processes SQL template with user parameters."""
    if not user_params:
        return sql_template
    
    processed_query = sql_template
    for key, value in user_params.items():
        placeholder = f"{{{key}}}"
        if isinstance(value, str) and not value.replace('.', '', 1).replace('-', '', 1).isdigit():
            processed_query = processed_query.replace(placeholder, f"'{value}'")
        else:
            processed_query = processed_query.replace(placeholder, str(value))
    
    return processed_query


def respond(status, body):
    """Formats Lambda response for API Gateway."""
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*"
        },
        "body": json.dumps(body)
    }
