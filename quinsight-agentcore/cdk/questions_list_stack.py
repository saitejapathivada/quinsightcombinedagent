"""Defines a separate stack for Questions List API endpoint."""
import json
from pathlib import Path

from aws_cdk import (
    Stack,
    Duration,
    CfnOutput,
    aws_apigateway as apigw,
    aws_lambda as lambda_,
    aws_dynamodb as dynamodb,
    aws_iam as iam,
)
from constructs import Construct


class QuestionsListStack(Stack):
    """
    Separate stack for questions list endpoint.
    This stack is independent and does not modify the existing deployed stack.
    Creates its own API Gateway to avoid any conflicts with the existing deployment.
    """

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Load environment configuration
        env_config = self._load_env_config()
        faq_table_name = env_config.get("faq_table_name", "quinstreet_query_cache")

        # 📊 Reference existing DynamoDB Table
        query_cache_table = dynamodb.Table.from_table_name(
            self, 'QueryCacheTable', faq_table_name
        )

        # 🔹 Create List Questions Lambda Function (scans DynamoDB for all questions)
        project_root = Path(__file__).resolve().parents[1]
        lambda_dir = project_root / 'lambda'

        list_questions_lambda = lambda_.Function(
            self, 'ListQuestionsHandler',
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler='list_questions_handler.lambda_handler',
            code=lambda_.Code.from_asset(str(lambda_dir)),
            timeout=Duration.seconds(30),
            environment={
                'FAQ_TABLE_NAME': faq_table_name
            }
        )

        # Grant DynamoDB scan permissions to List Questions Lambda
        list_questions_lambda.add_to_role_policy(iam.PolicyStatement(
            effect=iam.Effect.ALLOW,
            actions=[
                'dynamodb:Scan',
                'dynamodb:GetItem',
                'dynamodb:Query'
            ],
            resources=[query_cache_table.table_arn]
        ))

        # 🔹 Create API Gateway for Questions List
        # Using a separate API Gateway to avoid modifying the existing deployed stack
        api = apigw.RestApi(
            self, 'QuestionsListAPI',
            rest_api_name='Quinsight Questions List API',
            description='API for listing all questions from DynamoDB',
            deploy_options=apigw.StageOptions(
                stage_name='dev',
                tracing_enabled=True,
                metrics_enabled=True
            )
        )

        # 🔹 Create Questions List Endpoint - Connected to List Questions Lambda
        # Endpoint structure: /api/queries/faq
        api_resource = api.root.add_resource('api')
        queries_resource = api_resource.add_resource('queries')
        faq_resource = queries_resource.add_resource('faq')
        
        # Enable CORS on the FAQ resource - this automatically creates OPTIONS method
        faq_resource.add_cors_preflight(
            allow_origins=['*'],
            allow_methods=['GET', 'OPTIONS'],
            allow_headers=['Content-Type', 'X-Amz-Date', 'Authorization', 'X-Api-Key'],
            max_age=Duration.days(1)
        )
        
        list_questions_integration = apigw.LambdaIntegration(
            list_questions_lambda,
            proxy=True
        )

        # Add GET method for listing all questions
        faq_resource.add_method(
            'GET',
            list_questions_integration,
        )

        # Outputs
        CfnOutput(
            self, 'QuestionsAPIEndpoint',
            value=api.url,
            description='API Gateway endpoint URL for questions list API'
        )

        CfnOutput(
            self, 'QuestionsEndpoint',
            value=f'{api.url}api/queries/faq',
            description='Questions list endpoint: GET /api/queries/faq'
        )

        CfnOutput(
            self, 'ListQuestionsLambdaArn',
            value=list_questions_lambda.function_arn,
            description='List Questions Lambda Function ARN'
        )

    def _load_env_config(self):
        """
        Load environment configuration from env file.

        Returns:
            Dictionary containing environment configuration
        """
        # Get environment from CDK context, default to 'dev'
        env_name = self.node.try_get_context('env') or 'dev'

        project_root = Path(__file__).resolve().parents[1]
        env_file = project_root / 'env' / f'{env_name}.json'

        if not env_file.exists():
            # Fallback to dev.json if environment file doesn't exist
            env_file = project_root / 'env' / 'dev.json'
            if not env_file.exists():
                # Return default values if no env file exists
                return {
                    "faq_table_name": "quinstreet_query_cache"
                }

        with open(env_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
            # Handle empty JSON files
            if not config:
                return {
                    "faq_table_name": "quinstreet_query_cache"
                }
            return config

