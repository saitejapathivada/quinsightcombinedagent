'''Redshift Query Handler - Executes SQL queries in Redshift and returns results.'''
import json
import boto3
import os
import time

# Initialize AWS clients
redshift_data = boto3.client('redshift-data')

# Redshift configuration
REDSHIFT_WORKGROUP = os.getenv('REDSHIFT_WORKGROUP', 'quinstreet-redshift-serverless-workgroup')
REDSHIFT_DATABASE = os.getenv('REDSHIFT_DATABASE', 'dev')
REDSHIFT_DB_USER = os.getenv('REDSHIFT_DB_USER', 'awsuser')


def lambda_handler(event, context):
    """
    Executes SQL query in Redshift and returns query results.
    
    Expected input (from FAQ Lambda):
    {
        "sql_query": "SELECT * FROM quinstreet_financial_data_opt_v4 LIMIT 10"
    }
    
    Returns:
    Array of query results (rows) or error message
    """
    try:
        # Parse input - can be direct dict or from Lambda invoke
        if isinstance(event, dict) and 'sql_query' in event:
            sql_query = event['sql_query']
        elif isinstance(event.get('body'), str):
            body = json.loads(event.get('body', '{}'))
            sql_query = body.get('sql_query')
        else:
            body = event.get('body', event)
            sql_query = body.get('sql_query')
        
        if not sql_query:
            return {
                "error": "Missing sql_query",
                "statusCode": 400
            }
        
        print(f"Executing SQL query in Redshift: {sql_query}")
        
        # Execute SQL query in Redshift
        result = execute_redshift_query(sql_query)
        
        if result.get('success') == False:
            error_msg = result.get('error_message', 'Unknown error')
            print(f"Redshift query failed: {error_msg}")
            return {
                "error": "Query execution failed",
                "details": error_msg,
                "statusCode": 500
            }
        
        # Return only the query results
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

