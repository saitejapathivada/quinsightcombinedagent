"""
API Stack - Standalone REST APIs for Frontend

Creates:
1. API Gateway REST API for public endpoints
2. List Questions Lambda (GET /questions)
3. Future: More standalone APIs as needed

This stack is separate from Runtime stack to allow independent deployment.
"""

from pathlib import Path
from aws_cdk import (
    Stack,
    Duration,
    CfnOutput,
    aws_apigateway as apigw,
    aws_lambda as lambda_,
    aws_dynamodb as dynamodb,
    aws_logs as logs,
)
from constructs import Construct


class QuinstreetAPIStack(Stack):
    """API Stack for standalone REST APIs (separate from AgentCore Runtime)."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        faq_table_name: str,
        **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Import DynamoDB table from Runtime stack by name
        faq_table = dynamodb.Table.from_table_name(
            self,
            "ImportedFAQTable",
            table_name=faq_table_name
        )

        # ========================================
        # API Gateway REST API
        # ========================================
        api = apigw.RestApi(
            self,
            "QuinstreetAPI",
            rest_api_name="Quinstreet Analytics API",
            description="REST API for Quinstreet Analytics Platform frontend",
            deploy_options=apigw.StageOptions(
                stage_name="prod",
                tracing_enabled=True,
                metrics_enabled=True,
                throttling_rate_limit=100,
                throttling_burst_limit=200,
            ),
            default_cors_preflight_options=apigw.CorsOptions(
                allow_origins=apigw.Cors.ALL_ORIGINS,
                allow_methods=apigw.Cors.ALL_METHODS,
                allow_headers=["Content-Type", "X-Amz-Date", "Authorization", "X-Api-Key"],
                max_age=Duration.days(1),
            ),
        )

        # ========================================
        # List Questions Lambda
        # ========================================
        list_questions_lambda = lambda_.Function(
            self,
            "ListQuestionsLambda",
            function_name="quinstreet-list-questions",
            runtime=lambda_.Runtime.PYTHON_3_12,
            architecture=lambda_.Architecture.ARM_64,
            code=lambda_.Code.from_asset(
                str(Path(__file__).parent.parent.parent / "lambda"),
                exclude=["*.pyc", "__pycache__", "*.md", "faq_redshift_handler.py"]  # Only include list_questions_handler
            ),
            handler="list_questions_handler.lambda_handler",
            timeout=Duration.seconds(30),
            memory_size=256,
            environment={
                "FAQ_TABLE_NAME": faq_table.table_name,
            },
            log_retention=logs.RetentionDays.ONE_WEEK,
        )

        # Grant DynamoDB scan permissions
        faq_table.grant_read_data(list_questions_lambda)

        # ========================================
        # API Gateway Integration
        # ========================================
        # GET /questions endpoint
        questions_resource = api.root.add_resource("questions")
        
        questions_integration = apigw.LambdaIntegration(
            list_questions_lambda,
            proxy=True,
            integration_responses=[
                apigw.IntegrationResponse(
                    status_code="200",
                    response_parameters={
                        "method.response.header.Access-Control-Allow-Origin": "'*'"
                    }
                )
            ]
        )

        questions_resource.add_method(
            "GET",
            questions_integration,
            method_responses=[
                apigw.MethodResponse(
                    status_code="200",
                    response_parameters={
                        "method.response.header.Access-Control-Allow-Origin": True
                    }
                )
            ]
        )

        # OPTIONS for CORS preflight is automatically handled by default_cors_preflight_options above
        # No need to manually add OPTIONS method

        # ========================================
        # Outputs
        # ========================================
        CfnOutput(
            self,
            "APIEndpoint",
            value=api.url,
            description="API Gateway endpoint URL",
            export_name="QuinstreetAPIEndpoint",
        )

        CfnOutput(
            self,
            "QuestionsEndpoint",
            value=f"{api.url}questions",
            description="Questions list endpoint: GET /questions",
            export_name="QuestionsEndpoint",
        )

