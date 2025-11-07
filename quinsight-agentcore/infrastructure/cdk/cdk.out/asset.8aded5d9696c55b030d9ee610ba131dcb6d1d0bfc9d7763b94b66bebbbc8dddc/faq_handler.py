'''FAQ Path Lambda Handler - Fetches FAQ ID from DynamoDB and invokes Redshift Lambda to execute SQL query.'''
import json
import boto3
import os

# Initialize AWS clients
dynamodb = boto3.resource('dynamodb')
lambda_client = boto3.client('lambda')

# DynamoDB table
faq_table_name = os.getenv('FAQ_TABLE', 'quinstreet_query_cache')
faq_table = dynamodb.Table(faq_table_name)

# Redshift Lambda function name (set via environment variable)
REDSHIFT_LAMBDA_NAME = os.getenv('REDSHIFT_QUERY_LAMBDA_NAME', '')


def lambda_handler(event, context):
    """
    Fetches SQL query from DynamoDB and invokes Redshift Lambda to execute it.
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
        
        # Get Redshift Lambda name from environment
        redshift_lambda_name = REDSHIFT_LAMBDA_NAME
        
        if not redshift_lambda_name:
            return respond(500, {"error": "Redshift Lambda function name not configured"})
        
        print(f"Invoking Redshift Lambda: {redshift_lambda_name}")
        
        # Invoke Redshift Lambda
        response = lambda_client.invoke(
            FunctionName=redshift_lambda_name,
            InvocationType='RequestResponse',
            Payload=json.dumps({
                'sql_query': final_sql_query
            })
        )
        
        # Parse response
        response_payload = json.loads(response['Payload'].read())
        
        # Check for errors in response
        if isinstance(response_payload, dict) and 'error' in response_payload:
            return respond(response_payload.get('statusCode', 500), {
                "error": response_payload.get('error'),
                "details": response_payload.get('details', '')
            })
        
        # Return query results
        return respond(200, response_payload)
        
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
