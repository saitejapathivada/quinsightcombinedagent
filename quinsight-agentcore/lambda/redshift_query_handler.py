'''Redshift Query Handler - Executes SQL queries in Redshift and returns results.'''
import json
import boto3
import os
import time

# Initialize AWS clients
redshift_data = boto3.client('redshift-data')
lambda_client = boto3.client('lambda')

# Redshift/Dynamo configuration
REDSHIFT_WORKGROUP = os.getenv('REDSHIFT_WORKGROUP', 'quinstreet-redshift-serverless-workgroup')
REDSHIFT_DATABASE = os.getenv('REDSHIFT_DATABASE', 'dev')
REDSHIFT_DB_USER = os.getenv('REDSHIFT_DB_USER', 'awsuser')
FAQ_LAMBDA_NAME = os.getenv('FAQ_LAMBDA_NAME', '')

def _merge_user_params(target: dict, candidate):
    if candidate in (None, ''):
        return
    if isinstance(candidate, dict):
        target.update(candidate)
    elif isinstance(candidate, str):
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                target.update(parsed)
        except json.JSONDecodeError:
            pass

def lambda_handler(event, context):
    """
    Executes SQL query in Redshift and returns query results.

    Supports either direct sql_query payloads or question_id lookups via DynamoDB Lambda.
    """
    try:
        sql_query = None
        question_id = None
        user_params = {}

        # Direct event values
        if isinstance(event, dict):
            sql_query = event.get('sql_query') or sql_query
            question_id = event.get('question_id') or question_id
            _merge_user_params(user_params, event.get('user_params'))

        # Query string parameters (API Gateway GET)
        params = event.get('queryStringParameters') if isinstance(event, dict) else None
        if isinstance(params, dict):
            params = params or {}
            sql_query = params.get('sql') or params.get('query') or sql_query
            question_id = params.get('question_id') or question_id
            _merge_user_params(user_params, params.get('user_params'))

        # Body payload (string or dict)
        body = None
        if isinstance(event, dict) and 'body' in event:
            raw_body = event['body']
            if isinstance(raw_body, str):
                raw_body = raw_body or '{}'
                try:
                    body = json.loads(raw_body)
                except json.JSONDecodeError:
                    body = {}
            elif isinstance(raw_body, dict):
                body = raw_body
        elif isinstance(event, dict):
            body = event.get('body') if isinstance(event.get('body'), dict) else None

        if isinstance(body, dict):
            sql_query = body.get('sql_query') or sql_query
            question_id = body.get('question_id') or question_id
            _merge_user_params(user_params, body.get('user_params'))

        # Fetch SQL via DynamoDB Lambda if only question_id provided
        if not sql_query and question_id and FAQ_LAMBDA_NAME:
            payload = {
                "body": json.dumps({
                    "question_id": question_id,
                    "user_params": user_params
                })
            }
            response = lambda_client.invoke(
                FunctionName=FAQ_LAMBDA_NAME,
                InvocationType='RequestResponse',
                Payload=json.dumps(payload)
            )

            faq_payload = response.get('Payload')
            if faq_payload is None:
                return {
                    "error": "FAQ lambda invocation returned empty payload",
                    "statusCode": 500
                }

            raw_result = faq_payload.read()
            try:
                faq_result = json.loads(raw_result)
            except json.JSONDecodeError:
                return {
                    "error": "Failed to parse FAQ lambda response",
                    "details": raw_result.decode('utf-8') if isinstance(raw_result, bytes) else str(raw_result),
                    "statusCode": 500
                }

            if response.get('FunctionError') or faq_result.get('statusCode', 200) >= 400:
                return {
                    "error": "FAQ lambda invocation failed",
                    "details": faq_result.get('body', faq_result),
                    "statusCode": faq_result.get('statusCode', 500)
                }

            result_body = faq_result.get('body', {})
            if isinstance(result_body, str):
                try:
                    result_body = json.loads(result_body)
                except json.JSONDecodeError:
                    result_body = {}
            sql_query = result_body.get('sql_query')
            _merge_user_params(user_params, result_body.get('user_params'))

        if not sql_query and question_id and not FAQ_LAMBDA_NAME:
            return {
                "error": "FAQ_LAMBDA_NAME environment variable not configured",
                "statusCode": 500
            }

        if not sql_query:
            return {
                "error": "Missing sql_query or question_id",
                "statusCode": 400
            }

        print(f"Executing SQL query in Redshift: {sql_query}")

        result = execute_redshift_query(sql_query)

        if result.get('success') is False:
            error_msg = result.get('error_message', 'Unknown error')
            print(f"Redshift query failed: {error_msg}")
            return {
                "error": "Query execution failed",
                "details": error_msg,
                "statusCode": 500
            }

        return result.get('rows', [])

    except json.JSONDecodeError:
        return {
            "error": "Invalid JSON",
            "statusCode": 400
        }
    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        print(traceback.format_exc())
        return {
            "error": str(e),
            "statusCode": 500
        }


def execute_redshift_query(sql_query):
    """
    Executes SQL query in Redshift and returns results.
    Returns dict with 'success', 'rows', and 'error_message' keys.
    """
    try:
        print(f"Connecting to Redshift - Workgroup: {REDSHIFT_WORKGROUP}, Database: {REDSHIFT_DATABASE}, User: {REDSHIFT_DB_USER}")
        
        # Execute statement
        response = redshift_data.execute_statement(
            WorkgroupName=REDSHIFT_WORKGROUP,
            Database=REDSHIFT_DATABASE,
            Sql=sql_query
        )
        
        statement_id = response['Id']
        print(f"Redshift statement ID: {statement_id}")
        
        # Poll for completion
        max_attempts = 60
        attempt = 0
        
        while attempt < max_attempts:
            describe_response = redshift_data.describe_statement(Id=statement_id)
            status = describe_response['Status']
            
            print(f"Query status: {status} (attempt {attempt + 1}/{max_attempts})")
            
            if status == 'FINISHED':
                # Get all results with pagination
                all_rows = []
                result_response = redshift_data.get_statement_result(Id=statement_id)
                
                # Extract column names
                columns = [col['name'] for col in result_response['ColumnMetadata']]
                print(f"Query returned {len(result_response.get('Records', []))} rows in first page")
                
                # Process first page
                all_rows.extend(process_records(result_response.get('Records', []), columns))
                
                # Handle pagination
                next_token = result_response.get('NextToken')
                page_num = 1
                while next_token:
                    page_num += 1
                    print(f"Fetching page {page_num}...")
                    result_response = redshift_data.get_statement_result(
                        Id=statement_id,
                        NextToken=next_token
                    )
                    all_rows.extend(process_records(result_response.get('Records', []), columns))
                    next_token = result_response.get('NextToken')
                
                print(f"Total rows retrieved: {len(all_rows)}")
                return {
                    'success': True,
                    'rows': all_rows
                }
            
            elif status == 'FAILED' or status == 'ABORTED':
                error_msg = describe_response.get('Error', 'Unknown error')
                print(f"Query failed with status {status}: {error_msg}")
                return {
                    'success': False,
                    'error_message': error_msg,
                    'status': status
                }
            
            time.sleep(5)
            attempt += 1
        
        print(f"Query timeout after {max_attempts} attempts")
        return {
            'success': False,
            'error_message': f'Query execution timed out after {max_attempts * 5} seconds',
            'status': 'TIMEOUT'
        }
        
    except Exception as e:
        error_msg = str(e)
        print(f"Exception executing query: {error_msg}")
        import traceback
        print(traceback.format_exc())
        return {
            'success': False,
            'error_message': error_msg,
            'status': 'EXCEPTION'
        }


def process_records(records, columns):
    """Converts Redshift records to list of dictionaries."""
    rows = []
    for record in records:
        row_values = []
        for field in record:
            if 'stringValue' in field:
                row_values.append(field['stringValue'])
            elif 'longValue' in field:
                row_values.append(field['longValue'])
            elif 'doubleValue' in field:
                row_values.append(field['doubleValue'])
            elif 'booleanValue' in field:
                row_values.append(field['booleanValue'])
            elif 'isNull' in field and field['isNull']:
                row_values.append(None)
            else:
                row_values.append(None)
        
        row_dict = {columns[i]: row_values[i] for i in range(len(columns))}
        rows.append(row_dict)
    
    return rows

