"""
Shared Redshift Query Execution Module

Provides a clean, reusable interface for executing SQL queries on Amazon Redshift
provisioned clusters. This module is used by multiple agents and services to ensure
consistent database access patterns.

Industry Standard Pattern:
- Core function returns simple data structure (List[Dict])
- No business logic or agent-specific formatting
- Clear separation of concerns
- Easy to test and maintain

Usage:
    from shared.redshift import execute_query
    
    results = execute_query("SELECT * FROM table LIMIT 10")
    # Returns: List[Dict[str, Any]] where each dict represents a row

Authors: PTG Team
"""

import os
import logging
import re
import time
from typing import List, Dict, Any, Optional

# Try to import boto3 for Redshift Data API (preferred method)
try:
    import boto3
    from botocore.exceptions import ClientError
    BOTO3_AVAILABLE = True
except ImportError:
    BOTO3_AVAILABLE = False

# Try to import redshift_connector (fallback method)
try:
    import redshift_connector
    REDSHIFT_CONNECTOR_AVAILABLE = True
except ImportError:
    REDSHIFT_CONNECTOR_AVAILABLE = False

# Import centralized retry utilities
try:
    from shared.retry_utils import retry_with_backoff, get_circuit_breaker, CircuitBreakerError
    RETRY_UTILS_AVAILABLE = True
except ImportError:
    RETRY_UTILS_AVAILABLE = False
    # Fallback: no-op decorator if retry utils not available
    def retry_with_backoff(*args, **kwargs):
        def decorator(func):
            return func
        return decorator

logger = logging.getLogger(__name__)

# Load retry configuration from centralized config
try:
    from agents.queryexec.config import Config
    MAX_RETRIES = Config.MAX_RETRIES
    RETRY_DELAY = Config.RETRY_DELAY_SECONDS
    RETRY_MAX_DELAY = Config.RETRY_MAX_DELAY_SECONDS
    RETRY_BACKOFF_FACTOR = Config.RETRY_BACKOFF_FACTOR
    CIRCUIT_BREAKER_ENABLED = True
except ImportError:
    # Fallback to defaults if config not available
    MAX_RETRIES = 3
    RETRY_DELAY = 1.0
    RETRY_MAX_DELAY = 60.0
    RETRY_BACKOFF_FACTOR = 2.0
    CIRCUIT_BREAKER_ENABLED = False
    logger.warning("Could not load retry config, using defaults")

# Environment variables for Redshift cluster connection
REDSHIFT_HOST = os.getenv("REDSHIFT_HOST", "")
REDSHIFT_PORT = int(os.getenv("REDSHIFT_PORT", "5439"))
REDSHIFT_USER = os.getenv("REDSHIFT_USER", "")
REDSHIFT_PASSWORD = os.getenv("REDSHIFT_PASSWORD", "")
REDSHIFT_DATABASE = os.getenv("REDSHIFT_DATABASE", "")

# Redshift Data API configuration (preferred method)
REDSHIFT_CLUSTER_ID = os.getenv("REDSHIFT_CLUSTER_ID", "")
REDSHIFT_WORKGROUP_NAME = os.getenv("REDSHIFT_WORKGROUP_NAME", "")
REDSHIFT_IAM_ROLE = os.getenv("REDSHIFT_IAM_ROLE", None)

# Feature flag to control which method to use
# Set USE_REDSHIFT_DATA_API=false to use redshift_connector (legacy method)
USE_REDSHIFT_DATA_API = os.getenv("USE_REDSHIFT_DATA_API", "true").lower() == "true"

# Initialize circuit breakers for Redshift operations
if RETRY_UTILS_AVAILABLE and CIRCUIT_BREAKER_ENABLED:
    try:
        from agents.queryexec.config import Config
        _redshift_circuit_breaker = get_circuit_breaker(
            name="redshift_data_api",
            failure_threshold=Config.CIRCUIT_BREAKER_FAILURE_THRESHOLD,
            timeout=Config.CIRCUIT_BREAKER_TIMEOUT_SECONDS,
            success_threshold=Config.CIRCUIT_BREAKER_SUCCESS_THRESHOLD
        )
        logger.info("Redshift circuit breaker initialized")
    except Exception as e:
        logger.warning("Failed to initialize Redshift circuit breaker: %s", str(e))
        _redshift_circuit_breaker = None
else:
    _redshift_circuit_breaker = None


def _extract_cluster_identifier_from_host(host: str) -> Optional[str]:
    """
    Extract Redshift cluster identifier from hostname.
    
    Redshift hostname formats:
    - Provisioned: <cluster-identifier>.<account-number>.<region>.redshift.amazonaws.com
    - RA3/Serverless: <cluster-identifier>.<namespace-id>.<region>.redshift.amazonaws.com
    
    Args:
        host: Redshift hostname
        
    Returns:
        Cluster identifier or None if extraction fails
    """
    if not host:
        return None
    
    # Remove port if present (e.g., hostname:5439)
    host_without_port = host.split(':')[0]
    
    # Pattern: cluster-name.<anything>.<region>.redshift.amazonaws.com
    # This handles both account numbers (numeric) and namespace IDs (alphanumeric)
    pattern = r'^([^.]+)\.[^.]+\.redshift\.amazonaws\.com'
    match = re.match(pattern, host_without_port)
    if match:
        return match.group(1)
    
    # Fallback: extract first part before first dot
    # This handles custom domains or non-standard hostnames
    parts = host_without_port.split('.')
    if len(parts) > 0:
        return parts[0]
    
    return None


def _convert_data_api_value(value_dict: Dict[str, Any]) -> Any:
    """
    Convert Redshift Data API value dictionary to Python native type.
    
    Data API returns values as dicts like:
    - {"stringValue": "..."}
    - {"longValue": 123}
    - {"doubleValue": 123.45}
    - {"booleanValue": true}
    - {"isNull": true}
    
    Args:
        value_dict: Value dictionary from Data API
        
    Returns:
        Python native value (str, int, float, bool, None)
    """
    if not isinstance(value_dict, dict):
        return value_dict
    
    # Handle null values
    if value_dict.get("isNull", False):
        return None
    
    # Handle different value types (check in order of commonality)
    if "stringValue" in value_dict:
        value = value_dict["stringValue"]
        # Data API returns timestamps as strings, so we preserve them as-is
        # The caller can handle datetime parsing if needed
        return value
    elif "longValue" in value_dict:
        try:
            return int(value_dict["longValue"])
        except (ValueError, TypeError):
            # If conversion fails, return as string
            return str(value_dict["longValue"])
    elif "doubleValue" in value_dict:
        try:
            return float(value_dict["doubleValue"])
        except (ValueError, TypeError):
            # If conversion fails, return as string
            return str(value_dict["doubleValue"])
    elif "booleanValue" in value_dict:
        return bool(value_dict["booleanValue"])
    elif "blobValue" in value_dict:
        # Binary data - return as base64 string
        return value_dict["blobValue"]
    else:
        # Unknown type - try to return first value found, or None if empty
        values = [v for v in value_dict.values() if v is not None]
        if values:
            return values[0]
        return None


def _execute_query_data_api(sql_query: str) -> List[Dict[str, Any]]:
    """
    Execute SQL query using Redshift Data API (faster, Lambda-optimized).
    
    This method:
    - Uses HTTPS instead of direct SQL connections
    - No VPC networking overhead
    - No TCP connection handshake per query
    - Automatic retries and session management
    
    Args:
        sql_query: SQL query string to execute
        
    Returns:
        List of dictionaries representing result rows
        
    Raises:
        ValueError: If required configuration is missing
        RuntimeError: If query execution fails
    """
    if not BOTO3_AVAILABLE:
        raise RuntimeError(
            "boto3 is required for Redshift Data API. Install with: pip install boto3"
        )
    
    # Determine connection target: Serverless workgroup or provisioned cluster
    use_serverless = bool(REDSHIFT_WORKGROUP_NAME)
    cluster_id = None
    if not use_serverless:
        cluster_id = REDSHIFT_CLUSTER_ID
        if not cluster_id and REDSHIFT_HOST:
            cluster_id = _extract_cluster_identifier_from_host(REDSHIFT_HOST)
        if not cluster_id:
            raise ValueError(
                "REDSHIFT_WORKGROUP_NAME or REDSHIFT_CLUSTER_ID is required for Redshift Data API."
            )
    
    if not REDSHIFT_DATABASE:
        raise ValueError("REDSHIFT_DATABASE is required for Redshift Data API")
    
    # REDSHIFT_USER is always required for Data API (DbUser parameter)
    # REDSHIFT_IAM_ROLE is optional and used for future SecretArn-based authentication
    if not REDSHIFT_USER:
        raise ValueError("REDSHIFT_USER is required for Redshift Data API")
    
    # Track timing for performance analysis
    start_time = time.time()
    component_times = {}
    
    try:
        # Initialize Data API client
        client_start = time.time()
        data_api = boto3.client("redshift-data", region_name=os.getenv("AWS_REGION", "us-west-2"))
        component_times["client_init"] = time.time() - client_start
        
        if use_serverless:
            logger.info(
                "[PERF] Using Redshift Data API (BatchExecuteStatement) - workgroup: %s, database: %s",
                REDSHIFT_WORKGROUP_NAME,
                REDSHIFT_DATABASE
            )
            common_params = {
                "WorkgroupName": REDSHIFT_WORKGROUP_NAME,
                "Database": REDSHIFT_DATABASE,
            }
        else:
            logger.info(
                "[PERF] Using Redshift Data API (BatchExecuteStatement) - cluster: %s, database: %s",
                cluster_id,
                REDSHIFT_DATABASE
            )
            common_params = {
                "ClusterIdentifier": cluster_id,
                "Database": REDSHIFT_DATABASE,
            }
            # DbUser is required for provisioned clusters
            if not REDSHIFT_USER:
                raise ValueError("REDSHIFT_USER is required for Redshift Data API")
            common_params["DbUser"] = REDSHIFT_USER
        
        # Use BatchExecuteStatement for multi-statement queries (official AWS best practice)
        # BatchExecuteStatement executes statements sequentially within a single transaction
        # This ensures SET search_path applies to the SELECT query
        # Reference: https://docs.aws.amazon.com/redshift-data/latest/APIReference/API_BatchExecuteStatement.html
        
        sql_query_trimmed = sql_query.strip()
        # Remove trailing semicolon if present
        if sql_query_trimmed.endswith(';'):
            sql_query_trimmed = sql_query_trimmed[:-1].strip()
        
        batch_params = common_params.copy()
        batch_params["Sqls"] = [
            "SET search_path TO quinstreet_finance, public;",
            sql_query_trimmed
        ]
        
        # Submit batch statement
        batch_submit_start = time.time()
        logger.debug("Executing batch statement: SET search_path + SELECT query")
        batch_response = data_api.batch_execute_statement(**batch_params)
        batch_statement_id = batch_response["Id"]
        component_times["batch_submit"] = time.time() - batch_submit_start
        
        logger.info(
            "[PERF] BatchExecuteStatement submitted - ID: %s, time: %.3fs",
            batch_statement_id[:8], component_times["batch_submit"]
        )
        
        # Poll for batch completion with configurable timeout
        # Reference: https://docs.aws.amazon.com/redshift-data/latest/APIReference/API_DescribeStatement.html
        poll_interval = 0.25  # 250ms polling (AWS recommended)
        poll_count = 0
        polling_start = time.time()
        
        # Get query timeout from config (default: 60 seconds)
        try:
            from agents.queryexec.config import Config
            query_timeout = Config.QUERY_TIMEOUT_SECONDS
        except Exception:
            query_timeout = 60  # Default fallback
        
        logger.info("[TIMEOUT] Redshift query timeout set to %d seconds", query_timeout)
        
        while True:
            # Check if query execution has exceeded timeout
            elapsed = time.time() - polling_start
            if elapsed > query_timeout:
                error_msg = f"Query execution exceeded timeout of {query_timeout} seconds (elapsed: {elapsed:.1f}s)"
                logger.error("[TIMEOUT] %s", error_msg)
                # Attempt to cancel the query
                try:
                    data_api.cancel_statement(Id=batch_statement_id)
                    logger.info("[TIMEOUT] Successfully sent cancel request for statement %s", batch_statement_id[:8])
                except Exception as cancel_error:
                    logger.warning("[TIMEOUT] Failed to cancel statement: %s", str(cancel_error))
                raise RuntimeError(error_msg)
            
            desc = data_api.describe_statement(Id=batch_statement_id)
            status = desc["Status"]
            poll_count += 1
            
            if status in ("FAILED", "ABORTED"):
                error_msg = desc.get("Error", "Unknown error")
                raise RuntimeError(f"Redshift batch query failed: {error_msg}")
            
            if status == "FINISHED":
                component_times["polling"] = time.time() - polling_start
                logger.info(
                    "[PERF] Batch query finished - polls: %d, polling_time: %.3fs",
                    poll_count, component_times["polling"]
                )
                break
            
            # Log progress every 20 polls (5 seconds) for long-running queries
            if poll_count % 20 == 0:
                logger.debug("Batch query still running, status: %s (poll #%d, elapsed: %.1fs)", 
                           status, poll_count, elapsed)
            
            time.sleep(poll_interval)
        
        # Get SubStatements to find the SELECT statement (last one should have results)
        # Reference: https://docs.aws.amazon.com/redshift-data/latest/APIReference/API_SubStatementData.html
        substmt_start = time.time()
        desc = data_api.describe_statement(Id=batch_statement_id)
        sub_statements = desc.get("SubStatements", [])
        component_times["substmt_extraction"] = time.time() - substmt_start
        
        if not sub_statements:
            logger.error("Batch statement completed but no sub-statements found")
            raise RuntimeError("Batch statement completed but no sub-statements available")
        
        # Check for errors in sub-statements
        for sub_stmt in sub_statements:
            if sub_stmt.get("Status") in ("FAILED", "ABORTED"):
                error_msg = sub_stmt.get("Error", "Unknown error")
                raise RuntimeError(f"Sub-statement failed: {error_msg}")
        
        # Find the statement with results (should be the SELECT query, which is the last one)
        # Iterate backwards to find the first statement with HasResultSet=True
        result_statement_id = None
        for sub_stmt in reversed(sub_statements):
            if sub_stmt.get("HasResultSet", False):
                result_statement_id = sub_stmt["Id"]
                logger.info(
                    "[PERF] Found result sub-statement - ID: %s, extraction_time: %.3fs",
                    result_statement_id[:8], component_times["substmt_extraction"]
                )
                break
        
        if not result_statement_id:
            # No statement has results (e.g., all DDL or SET commands)
            logger.info("Query completed but no sub-statement has result set")
            return []
        
        # Small delay to ensure result set is fully available
        time.sleep(0.2)
        
        # Fetch results using the sub-statement ID with centralized retry configuration
        # Reference: https://docs.aws.amazon.com/redshift-data/latest/APIReference/API_GetStatementResult.html
        retry_delay = RETRY_DELAY
        result_rows = None
        result_fetch_start = time.time()
        
        for attempt in range(MAX_RETRIES):
            try:
                result_rows = data_api.get_statement_result(Id=result_statement_id)
                component_times["result_fetch"] = time.time() - result_fetch_start
                if attempt > 0:
                    logger.info(
                        "[PERF] Successfully retrieved results after %d retries, fetch_time: %.3fs",
                        attempt, component_times["result_fetch"]
                    )
                else:
                    logger.info(
                        "[PERF] Results fetched successfully - fetch_time: %.3fs",
                        component_times["result_fetch"]
                    )
                break
            except ClientError as e:
                error_code = e.response.get("Error", {}).get("Code", "")
                error_msg = e.response.get("Error", {}).get("Message", "")
                
                if error_code == "ResourceNotFoundException" and "does not have result" in error_msg:
                    if attempt < MAX_RETRIES - 1:
                        logger.info(
                            "Result not ready yet for sub-statement %s, retrying in %.1fs (attempt %d/%d)",
                            result_statement_id[:8], retry_delay, attempt + 1, MAX_RETRIES
                        )
                        time.sleep(retry_delay)
                        # Exponential backoff with max delay from centralized config
                        retry_delay = min(retry_delay * RETRY_BACKOFF_FACTOR, RETRY_MAX_DELAY)
                        
                        # Re-check the sub-statement status before retrying
                        sub_desc = data_api.describe_statement(Id=result_statement_id)
                        has_result_set = sub_desc.get("HasResultSet", False)
                        if not has_result_set:
                            logger.info("Sub-statement no longer has result set after retry check")
                            return []
                        continue
                    else:
                        # After all retries, verify one more time
                        sub_desc = data_api.describe_statement(Id=result_statement_id)
                        has_result_set = sub_desc.get("HasResultSet", False)
                        if not has_result_set:
                            logger.info("Sub-statement has no result set after all retries")
                            return []
                        raise RuntimeError(
                            f"Query completed but result is not available after {MAX_RETRIES} retries: {error_msg}"
                        )
                else:
                    # Other errors should be raised immediately
                    logger.error("Unexpected error during result retrieval: %s - %s", error_code, error_msg)
                    raise
        
        if result_rows is None:
            raise RuntimeError("Failed to retrieve query results after retries")
        
        # Extract column names (same for all pages)
        conversion_start = time.time()
        column_metadata = result_rows.get("ColumnMetadata", [])
        if not column_metadata:
            # No columns - empty result set
            logger.info("Query returned empty result set (no columns)")
            return []
        
        column_names = [col["name"] for col in column_metadata]
        
        # Convert records to list of dictionaries
        output = []
        records = result_rows.get("Records", [])
        
        if not records:
            logger.info("Query returned empty result set (no records)")
            return []
        
        # Process first page of records
        for record_idx, record in enumerate(records):
            if not isinstance(record, list):
                logger.warning("Record %d is not a list, skipping", record_idx)
                continue
            
            # Handle cases where record length doesn't match column count
            if len(record) != len(column_names):
                logger.warning(
                    "Record %d has %d values but expected %d columns, truncating/padding",
                    record_idx, len(record), len(column_names)
                )
                # Truncate or pad as needed
                record = list(record[:len(column_names)]) + [None] * max(0, len(column_names) - len(record))
            
            row = {}
            for col_name, value_dict in zip(column_names, record):
                try:
                    # Convert Data API value format to Python native type
                    value = _convert_data_api_value(value_dict)
                    row[col_name] = value
                except Exception as e:
                    logger.warning("Error converting value for column %s: %s, using None", col_name, str(e))
                    row[col_name] = None
            output.append(row)
        
        # Handle pagination if results are large (Data API has 100MB limit per request)
        pagination_start = time.time()
        next_token = result_rows.get("NextToken")
        page_count = 1
        while next_token:
            try:
                result_rows = data_api.get_statement_result(Id=result_statement_id, NextToken=next_token)
                records = result_rows.get("Records", [])
                
                for record_idx, record in enumerate(records):
                    if not isinstance(record, list):
                        logger.warning("Paginated record %d is not a list, skipping", record_idx)
                        continue
                    
                    # Handle cases where record length doesn't match column count
                    if len(record) != len(column_names):
                        logger.warning(
                            "Paginated record %d has %d values but expected %d columns, truncating/padding",
                            record_idx, len(record), len(column_names)
                        )
                        # Truncate or pad as needed
                        record = list(record[:len(column_names)]) + [None] * max(0, len(column_names) - len(record))
                    
                    row = {}
                    for col_name, value_dict in zip(column_names, record):
                        try:
                            value = _convert_data_api_value(value_dict)
                            row[col_name] = value
                        except Exception as e:
                            logger.warning("Error converting value for column %s in paginated result: %s, using None", col_name, str(e))
                            row[col_name] = None
                    output.append(row)
                
                next_token = result_rows.get("NextToken")
                page_count += 1
                logger.debug("Fetched page %d, total rows so far: %d", page_count, len(output))
            except ClientError as e:
                error_code = e.response.get("Error", {}).get("Code", "")
                error_msg = e.response.get("Error", {}).get("Message", "")
                
                if error_code == "ResourceNotFoundException":
                    # Check if it's specifically about "does not have result" or pagination ended
                    if "does not have result" in error_msg.lower() or "not found" in error_msg.lower():
                        logger.debug("No more paginated results available: %s", error_msg)
                        break
                    else:
                        # Unexpected ResourceNotFoundException
                        logger.warning("Unexpected ResourceNotFoundException during pagination: %s", error_msg)
                        raise
                else:
                    # Other errors should be raised
                    raise
        
        component_times["data_conversion"] = time.time() - conversion_start
        if next_token:
            component_times["pagination"] = time.time() - pagination_start
        else:
            component_times["pagination"] = 0
        
        total_time = time.time() - start_time
        component_times["total"] = total_time
        
        # Log comprehensive performance metrics
        if page_count > 1:
            logger.info(
                "[PERF] Data API execution complete - rows: %d, pages: %d, total_time: %.3fs",
                len(output), page_count, total_time
            )
        else:
            logger.info(
                "[PERF] Data API execution complete - rows: %d, total_time: %.3fs",
                len(output), total_time
            )
        
        # Log detailed component breakdown
        logger.info(
            "[PERF] Component breakdown - client_init: %.3fs, batch_submit: %.3fs, "
            "polling: %.3fs, substmt_extraction: %.3fs, result_fetch: %.3fs, "
            "data_conversion: %.3fs, pagination: %.3fs",
            component_times.get("client_init", 0),
            component_times.get("batch_submit", 0),
            component_times.get("polling", 0),
            component_times.get("substmt_extraction", 0),
            component_times.get("result_fetch", 0),
            component_times.get("data_conversion", 0),
            component_times.get("pagination", 0)
        )
        
        return output
        
    except ClientError as e:
        error_code = e.response.get("Error", {}).get("Code", "Unknown")
        error_msg = e.response.get("Error", {}).get("Message", str(e))
        logger.error("Redshift Data API error [%s]: %s", error_code, error_msg, exc_info=True)
        raise RuntimeError(f"Redshift Data API error: {error_msg}") from e
    except Exception as e:
        error_msg = f"Unexpected error executing Redshift query via Data API: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise RuntimeError(error_msg) from e


def _execute_query_connector(sql_query: str) -> List[Dict[str, Any]]:
    """
    Execute SQL query using redshift_connector (legacy method).
    
    This is the original implementation maintained for backward compatibility.
    
    Args:
        sql_query: SQL query string to execute
        
    Returns:
        List of dictionaries representing result rows
        
    Raises:
        ValueError: If required configuration is missing
        RuntimeError: If query execution fails
    """
    # Track timing for performance analysis
    start_time = time.time()
    component_times = {}
    
    if not REDSHIFT_CONNECTOR_AVAILABLE:
        raise RuntimeError(
            "redshift-connector is required. Install with: pip install redshift-connector"
        )
    
    # Validate connection parameters
    if not all([REDSHIFT_HOST, REDSHIFT_USER, REDSHIFT_PASSWORD, REDSHIFT_DATABASE]):
        error_msg = (
            "Redshift connection details are missing from environment variables. "
            "Required: REDSHIFT_HOST, REDSHIFT_USER, REDSHIFT_PASSWORD, REDSHIFT_DATABASE"
        )
        logger.error(error_msg)
        raise ValueError(error_msg)
    
    conn = None
    try:
        logger.info(
            "[PERF] Using redshift_connector (legacy method) - host: %s:%s/%s",
            REDSHIFT_HOST,
            REDSHIFT_PORT,
            REDSHIFT_DATABASE
        )
        
        # Connection establishment
        connection_start = time.time()
        
        # Connect to Redshift provisioned cluster
        conn = redshift_connector.connect(
            host=REDSHIFT_HOST,
            port=REDSHIFT_PORT,
            database=REDSHIFT_DATABASE,
            user=REDSHIFT_USER,
            password=REDSHIFT_PASSWORD,
        )
        
        component_times["connection"] = time.time() - connection_start
        logger.info("[PERF] Connection established - time: %.3fs", component_times["connection"])
        
        # Create cursor
        cursor = conn.cursor()
        
        # Set search_path to include quinstreet_finance schema for easier querying
        set_path_start = time.time()
        logger.debug("Setting search_path to quinstreet_finance, public")
        cursor.execute("SET search_path TO quinstreet_finance, public;")
        component_times["set_search_path"] = time.time() - set_path_start
        
        # Execute SQL query
        query_exec_start = time.time()
        logger.info("Executing SQL query")
        cursor.execute(sql_query)
        component_times["query_execution"] = time.time() - query_exec_start
        
        # Fetch all results
        fetch_start = time.time()
        rows = cursor.fetchall()
        component_times["fetch_results"] = time.time() - fetch_start
        
        # Get column names from cursor description
        column_names = (
            [desc[0] for desc in cursor.description]
            if cursor.description
            else []
        )
        
        # Convert rows to dictionaries and serialize datetime objects to strings
        conversion_start = time.time()
        result = []
        for row in rows:
            row_dict = {}
            for col_name, col_value in zip(column_names, row):
                # Convert datetime/date objects to ISO format strings for JSON serialization
                if hasattr(col_value, "isoformat"):
                    row_dict[col_name] = col_value.isoformat()
                elif col_value is None:
                    row_dict[col_name] = None
                else:
                    row_dict[col_name] = col_value
            result.append(row_dict)
        
        component_times["data_conversion"] = time.time() - conversion_start
        total_time = time.time() - start_time
        component_times["total"] = total_time
        
        # Log comprehensive performance metrics
        logger.info(
            "[PERF] redshift_connector execution complete - rows: %d, total_time: %.3fs",
            len(result), total_time
        )
        logger.info(
            "[PERF] Component breakdown - connection: %.3fs, set_search_path: %.3fs, "
            "query_execution: %.3fs, fetch_results: %.3fs, data_conversion: %.3fs",
            component_times.get("connection", 0),
            component_times.get("set_search_path", 0),
            component_times.get("query_execution", 0),
            component_times.get("fetch_results", 0),
            component_times.get("data_conversion", 0)
        )
        
        return result
        
    except redshift_connector.Error as e:
        error_msg = f"Redshift database error: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise RuntimeError(f"Redshift query failed: {str(e)}") from e
    except Exception as e:
        error_msg = f"Unexpected error executing Redshift query: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise RuntimeError(error_msg) from e
    finally:
        if conn:
            conn.close()
            logger.debug("Redshift connection closed")


def execute_query(sql_query: str) -> List[Dict[str, Any]]:
    """
    Execute SQL query on Redshift provisioned cluster.
    
    This is the core database access function following industry standard patterns:
    - Simple input/output contract
    - Returns raw query results as List[Dict]
    - No business logic or agent-specific formatting
    - Proper error handling and resource cleanup
    
    The function automatically selects the best method based on configuration:
    - Redshift Data API (default, faster for Lambda): Uses HTTPS, no VPC overhead
    - redshift_connector (fallback): Direct SQL connection via VPC
    
    Both methods:
    - Set search_path to quinstreet_finance, public
    - Execute the SQL query
    - Convert results to list of dictionaries
    - Handle datetime serialization for JSON compatibility
    
    The function will automatically fall back to redshift_connector if:
    - Cluster identifier cannot be extracted from hostname
    - Data API is not properly configured
    - Data API execution fails
    
    Args:
        sql_query: SQL query string to execute (SELECT queries only)
        
    Returns:
        List of dictionaries representing result rows. Each dictionary maps
        column names to values. Empty list if no results.
        
        Example:
            [
                {"column1": "value1", "column2": 123},
                {"column1": "value2", "column2": 456}
            ]
        
    Raises:
        ValueError: If Redshift connection details are missing from environment
        RuntimeError: If query execution fails
        
    Example:
        >>> from shared.redshift import execute_query
        >>> results = execute_query("SELECT vendor_name, revenue FROM vendors LIMIT 5")
        >>> print(results)
        [{"vendor_name": "Vendor A", "revenue": 10000}, ...]
    """
    # Track overall execution method and timing
    method_start = time.time()
    
    # Check if we should attempt Data API
    should_use_data_api = USE_REDSHIFT_DATA_API and BOTO3_AVAILABLE
    
    if should_use_data_api:
        logger.info("[PERF] Attempting Redshift Data API (BatchExecuteStatement)")
        # Pre-check: Verify we can determine connection target before attempting Data API
        # Serverless uses workgroup name, provisioned uses cluster identifier
        if REDSHIFT_WORKGROUP_NAME:
            cluster_id = None  # not needed for serverless
        else:
            cluster_id = REDSHIFT_CLUSTER_ID
            if not cluster_id and REDSHIFT_HOST:
                cluster_id = _extract_cluster_identifier_from_host(REDSHIFT_HOST)

        # If we can't determine connection target, skip Data API and use connector
        if not REDSHIFT_WORKGROUP_NAME and not cluster_id:
            if REDSHIFT_CONNECTOR_AVAILABLE and all([REDSHIFT_HOST, REDSHIFT_USER, REDSHIFT_PASSWORD, REDSHIFT_DATABASE]):
                logger.warning(
                    "[PERF] Cluster identifier could not be extracted from hostname '%s'. "
                    "Falling back to redshift_connector. To use Data API, set REDSHIFT_CLUSTER_ID explicitly.",
                    REDSHIFT_HOST
                )
                return _execute_query_connector(sql_query)
            else:
                # Can't use either method
                raise ValueError(
                    "Cannot use Redshift Data API (cluster identifier not found) and "
                    "redshift_connector is not available or misconfigured. "
                    "Either set REDSHIFT_CLUSTER_ID explicitly or ensure redshift_connector is properly configured."
                )
        
        # We have a cluster ID, attempt Data API
        try:
            result = _execute_query_data_api(sql_query)
            method_time = time.time() - method_start
            logger.info(
                "[PERF] execute_query completed using Data API - total_method_time: %.3fs",
                method_time
            )
            return result
        except (ValueError, RuntimeError) as e:
            # If Data API fails, fall back to connector if available
            if REDSHIFT_CONNECTOR_AVAILABLE and all([REDSHIFT_HOST, REDSHIFT_USER, REDSHIFT_PASSWORD, REDSHIFT_DATABASE]):
                logger.warning(
                    "[PERF] Redshift Data API failed, falling back to redshift_connector: %s",
                    str(e)
                )
                result = _execute_query_connector(sql_query)
                method_time = time.time() - method_start
                logger.info(
                    "[PERF] execute_query completed using redshift_connector (fallback) - total_method_time: %.3fs",
                    method_time
                )
                return result
            else:
                # Can't fall back, raise the error
                raise
    
    # Use redshift_connector (either explicitly requested or as fallback)
    elif REDSHIFT_CONNECTOR_AVAILABLE:
        logger.info("[PERF] Using redshift_connector (explicitly requested or Data API disabled)")
        result = _execute_query_connector(sql_query)
        method_time = time.time() - method_start
        logger.info(
            "[PERF] execute_query completed using redshift_connector - total_method_time: %.3fs",
            method_time
        )
        return result
    else:
        raise RuntimeError(
            "Neither Redshift Data API (boto3) nor redshift_connector is available. "
            "Install boto3 (preferred) or redshift-connector."
        )

