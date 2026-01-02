"""
Infrastructure Spend Handler - AWS Cost Explorer API Integration

Retrieves infrastructure spend data for the last 30 days using AWS Cost Explorer API.
Follows AWS best practices from official documentation:
- Uses filtering to refine queries
- Implements caching recommendations
- Handles pagination correctly
- Optimizes query performance

Reference:
- https://docs.aws.amazon.com/cost-management/latest/userguide/ce-api.html
- https://docs.aws.amazon.com/cost-management/latest/userguide/ce-api-best-practices.html
"""

import json
import os
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from decimal import Decimal

import boto3
from botocore.exceptions import ClientError

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize Cost Explorer client
# Cost Explorer API is only available in us-east-1 (as per AWS documentation)
cost_explorer = boto3.client('ce', region_name='us-east-1')


def lambda_handler(event: dict, context: Any) -> dict:
    """
    Get infrastructure spend for the last 30 days.
    
    Expected event (API Gateway proxy style):
    GET /infrastructure-spend
    
    Authorization:
    - Validated by API Gateway Azure AD authorizer before this Lambda is invoked
    - JWT token must be present in Authorization header
    
    Returns:
    {
        "total_spend": 157.11,
        "previous_period_spend": 140.20,
        "trend_percentage": 12.0,
        "daily_average": 5.24,
        "cost_centers": {
            "Compute": {"amount": 106.83, "percentage": 68},
            "Storage": {"amount": 34.56, "percentage": 22},
            "Network": {"amount": 15.72, "percentage": 10}
        },
        "period": {
            "start": "2024-12-01",
            "end": "2024-12-31"
        }
    }
    """
    try:
        # Calculate date ranges (following best practice: restrict time range)
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=30)
        previous_start_date = start_date - timedelta(days=30)
        
        # Get current 30-day period costs
        logger.info(f"Fetching cost data from {start_date} to {end_date}")
        current_spend_data = get_cost_and_usage(
            start_date=start_date,
            end_date=end_date
        )
        
        # Get previous 30-day period costs (for trend comparison)
        logger.info(f"Fetching previous period cost data from {previous_start_date} to {start_date}")
        previous_spend_data = get_cost_and_usage(
            start_date=previous_start_date,
            end_date=start_date
        )
        
        # Parse results
        total_spend = current_spend_data.get('total_cost', 0)
        previous_total = previous_spend_data.get('total_cost', 0)
        cost_by_service = current_spend_data.get('cost_by_service', {})
        
        # Calculate trend
        trend_percentage = 0.0
        if previous_total > 0:
            trend_percentage = ((total_spend - previous_total) / previous_total) * 100
        
        daily_average = total_spend / 30.0 if total_spend > 0 else 0.0
        
        # Categorize services into cost centers
        cost_centers = categorize_cost_centers(cost_by_service, total_spend)
        
        response_data = {
            'total_spend': round(float(total_spend), 4),
            'previous_period_spend': round(float(previous_total), 4),
            'trend_percentage': round(trend_percentage, 2),
            'daily_average': round(daily_average, 4),
            'cost_centers': cost_centers,
            'period': {
                'start': start_date.isoformat(),
                'end': end_date.isoformat()
            }
        }
        
        logger.info(f"Successfully retrieved cost data: ${total_spend:.2f} total spend")
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Cache-Control': 'public, max-age=3600'  # Cache for 1 hour (best practice)
            },
            'body': json.dumps(response_data, default=str)
        }
        
    except ClientError as e:
        error_code = e.response.get('Error', {}).get('Code', 'Unknown')
        error_message = e.response.get('Error', {}).get('Message', str(e))
        logger.error(f"AWS Cost Explorer API error: {error_code} - {error_message}")
        
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'error': 'Failed to retrieve cost data',
                'code': error_code,
                'message': error_message
            })
        }
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'error': 'Internal server error',
                'message': str(e)
            })
        }


def get_cost_and_usage(start_date: datetime.date, end_date: datetime.date) -> Dict[str, Any]:
    """
    Get cost and usage data from Cost Explorer API.
    
    Follows AWS best practices from official documentation:
    - Uses filtering to refine queries (GroupBy SERVICE dimension)
    - Restricts time range to smaller interval (30 days)
    - Uses DAILY granularity for better performance
    - Handles pagination correctly
    - Identifies exact dataset before submitting queries
    
    Reference: https://docs.aws.amazon.com/cost-management/latest/userguide/ce-api-best-practices.html
    
    Args:
        start_date: Start date for cost query
        end_date: End date for cost query
        
    Returns:
        Dictionary with 'total_cost' and 'cost_by_service' keys
    """
    total_cost = Decimal('0')
    cost_by_service = {}
    next_page_token = None
    
    # Best practice: Use filtering and grouping to limit result set
    # GroupBy SERVICE dimension to get per-service costs
    group_by = [
        {
            'Type': 'DIMENSION',
            'Key': 'SERVICE'  # Group by AWS service
        }
    ]
    
    # Use DAILY granularity for better performance (as per best practices)
    # Cost Explorer can access up to 13 months of historical data
    while True:
        try:
            request_params = {
                'TimePeriod': {
                    'Start': start_date.strftime('%Y-%m-%d'),
                    'End': end_date.strftime('%Y-%m-%d')
                },
                'Granularity': 'DAILY',  # Best practice: Use appropriate granularity
                'Metrics': ['UnblendedCost'],  # Actual costs charged
                'GroupBy': group_by
            }
            
            # Handle pagination (best practice: identify exact dataset)
            if next_page_token:
                request_params['NextPageToken'] = next_page_token
            
            logger.debug(f"Cost Explorer API request: {json.dumps(request_params, default=str)}")
            
            response = cost_explorer.get_cost_and_usage(**request_params)
            
            # Process results
            for result in response.get('ResultsByTime', []):
                for group in result.get('Groups', []):
                    service = group['Keys'][0]  # Service name
                    amount_str = group['Metrics']['UnblendedCost']['Amount']
                    amount = Decimal(amount_str)
                    
                    # Aggregate costs by service
                    cost_by_service[service] = cost_by_service.get(service, Decimal('0')) + amount
                    total_cost += amount
            
            # Check for pagination
            next_page_token = response.get('NextPageToken')
            if not next_page_token:
                break
                
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', '')
            if error_code == 'DataNotAvailable':
                # Cost Explorer data may not be available yet (takes up to 24 hours)
                logger.warning("Cost Explorer data not yet available for this period")
                break
            else:
                raise
    
    return {
        'total_cost': float(total_cost),
        'cost_by_service': {k: float(v) for k, v in cost_by_service.items()}
    }


def categorize_cost_centers(cost_by_service: Dict[str, float], total_cost: float) -> Dict[str, Dict[str, Any]]:
    """
    Categorize AWS services into cost centers: Compute, Storage, Network.
    
    Maps only AWS resources actually used in the Quinstreet project:
    
    Infrastructure Stack: ECR, CodeBuild, S3, CloudWatch Logs
    Runtime Stack: DynamoDB, Lambda, Bedrock AgentCore, Bedrock Models, X-Ray, AWS Marketplace, VPC (if configured)
    API Stack: API Gateway, Lambda, CloudWatch Logs
    External: Redshift, Redshift Data API
    
    Args:
        cost_by_service: Dictionary mapping service names to costs
        total_cost: Total cost for percentage calculations
        
    Returns:
        Dictionary with Compute, Storage, and Network cost centers
    """
    # ========================================
    # COMPUTE SERVICES (Actually Used)
    # ========================================
    compute_services = {
        # Lambda Functions (Runtime + API stacks)
        'AWS Lambda',
        
        # Bedrock AgentCore Runtime (Supervisor Agent)
        'Amazon Bedrock AgentCore',
        'Amazon Bedrock Agent Core',
        'Amazon Bedrock AgentCore Runtime',
        
        # CodeBuild (Docker image builds)
        'AWS CodeBuild',
        
        # Bedrock LLM Inference (model compute - major cost driver)
        'Amazon Bedrock',
        
        # Redshift Compute (data warehouse - external but used)
        'Amazon Redshift',
        'Amazon Redshift Serverless',
        'Redshift Data API',  # If shown separately
        
        # EC2 (only if VPC is configured for Redshift access)
        'Amazon Elastic Compute Cloud - Compute',
        'EC2-Other',
        
        # CloudWatch (monitoring - compute overhead)
        'AmazonCloudWatch',
        'Amazon CloudWatch',
        
        # X-Ray (distributed tracing)
        'AWS X-Ray',
        
        # AWS Marketplace (Bedrock model subscriptions)
        'AWS Marketplace',
    }
    
    # ========================================
    # STORAGE SERVICES (Actually Used)
    # ========================================
    storage_services = {
        # DynamoDB (4 tables: FAQ, Metadata Instructions, Saved Queries, Recent Queries)
        'Amazon DynamoDB',
        
        # S3 (build artifacts, source code bucket, deployment artifacts)
        'Amazon Simple Storage Service',
        'Amazon S3',
        
        # ECR (container image storage)
        'Amazon EC2 Container Registry (ECR)',
        'Amazon Elastic Container Registry',
        
        # CloudWatch Logs (Lambda logs, CodeBuild logs, AgentCore logs)
        'Amazon CloudWatch Logs',
        
        # Redshift Storage (if using provisioned cluster)
        'Amazon Redshift Storage',
    }
    
    # ========================================
    # NETWORK SERVICES (Actually Used)
    # ========================================
    network_services = {
        # API Gateway (REST API endpoints)
        'Amazon API Gateway',
        'AmazonApiGateway',
        
        # Data Transfer (inter-service data transfer)
        'AWS Data Transfer',
        'Data Transfer',
        
        # VPC (NAT Gateway, VPC endpoints - only if VPC is configured)
        'Amazon Virtual Private Cloud',
        'Amazon VPC',
        'NAT Gateway',
        'VPC Endpoints',
    }
    
    # Initialize cost centers
    compute_cost = Decimal('0')
    storage_cost = Decimal('0')
    network_cost = Decimal('0')
    
    # Categorize each service (case-insensitive matching)
    for service, cost in cost_by_service.items():
        service_lower = service.lower()
        cost_decimal = Decimal(str(cost))
        
        # Check compute services
        if any(compute_svc.lower() in service_lower for compute_svc in compute_services):
            compute_cost += cost_decimal
        # Check storage services
        elif any(storage_svc.lower() in service_lower for storage_svc in storage_services):
            storage_cost += cost_decimal
        # Check network services
        elif any(network_svc.lower() in service_lower for network_svc in network_services):
            network_cost += cost_decimal
        else:
            # Unknown service - categorize based on common patterns from our actual services
            if any(keyword in service_lower for keyword in [
                'lambda', 'bedrock', 'codebuild', 'redshift', 'xray', 'marketplace'
            ]):
                compute_cost += cost_decimal
            elif any(keyword in service_lower for keyword in [
                's3', 'dynamodb', 'ecr', 'logs'
            ]):
                storage_cost += cost_decimal
            elif any(keyword in service_lower for keyword in [
                'api', 'gateway', 'transfer', 'vpc', 'nat'
            ]):
                network_cost += cost_decimal
            else:
                # Default to compute for unknown services
                compute_cost += cost_decimal
    
    # Calculate percentages
    compute_pct = (float(compute_cost) / total_cost * 100) if total_cost > 0 else 0
    storage_pct = (float(storage_cost) / total_cost * 100) if total_cost > 0 else 0
    network_pct = (float(network_cost) / total_cost * 100) if total_cost > 0 else 0
    
    return {
        'Compute': {
            'amount': round(float(compute_cost), 4),
            'percentage': round(compute_pct, 2)
        },
        'Storage': {
            'amount': round(float(storage_cost), 4),
            'percentage': round(storage_pct, 2)
        },
        'Network': {
            'amount': round(float(network_cost), 4),
            'percentage': round(network_pct, 2)
        }
    }

