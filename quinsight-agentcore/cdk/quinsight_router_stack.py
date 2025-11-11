"""Defines the API Gateway routing structure for Quinsight Router."""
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


class QuinsightRouterStack(Stack):
    def __init__(
        self, 
        scope: Construct, 
        construct_id: str,
        viz_agent_endpoint_id: str = None,
        **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # 📊 Reference existing DynamoDB Table
        query_cache_table = dynamodb.Table.from_table_name(
            self, 'QueryCacheTable', 'quinstreet_query_cache'
        )

        # 🔹 Create FAQ Lambda Function (queries DynamoDB + Redshift, calls AgentCore for viz)
        project_root = Path(__file__).resolve().parents[1]
        lambda_dir = project_root / 'lambda'

        # Environment variables for FAQ Lambda
        lambda_env = {
            'FAQ_TABLE': 'quinstreet_query_cache',
            'REDSHIFT_WORKGROUP': 'quinstreet-redshift-serverless-workgroup',
            'REDSHIFT_DATABASE': 'dev'
        }
        
        # Add viz agent endpoint if provided
        if viz_agent_endpoint_id:
            lambda_env['VIZ_AGENT_ENDPOINT_ID'] = viz_agent_endpoint_id
        
        faq_lambda = lambda_.Function(
            self, 'FAQHandler',
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler='faq_redshift_handler.lambda_handler',
            code=lambda_.Code.from_asset(str(lambda_dir)),  # Only lambda folder (no agents)
            timeout=Duration.seconds(300),  # 5 minutes to allow for Redshift + AgentCore
            environment=lambda_env
        )

        # Grant DynamoDB permissions
        query_cache_table.grant_read_data(faq_lambda)

        # Grant Redshift Data API permissions directly to FAQ Lambda
        faq_lambda.add_to_role_policy(iam.PolicyStatement(
            effect=iam.Effect.ALLOW,
            actions=[
                'redshift-data:ExecuteStatement',
                'redshift-data:DescribeStatement',
                'redshift-data:GetStatementResult',
                'redshift-data:CancelStatement',
                'redshift-serverless:GetWorkgroup',
                'redshift-serverless:GetCredentials'
            ],
            resources=['*']
        ))
        
        # Grant Bedrock AgentCore permissions to invoke viz agent
        if viz_agent_endpoint_id:
            faq_lambda.add_to_role_policy(iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    'bedrock:InvokeAgentEndpoint',
                    'bedrock:InvokeAgent'
                ],
                resources=[
                    f'arn:aws:bedrock:{self.region}:{self.account}:agent-runtime/*'
                ]
        ))

        # 🔹 Create API Gateway
        api = apigw.RestApi(
            self, 'QuinsightRouterAPI',
            rest_api_name='Quinsight Router API',
            description='Routes FAQ queries to Redshift',
            deploy_options=apigw.StageOptions(
                stage_name='dev',
                tracing_enabled=True,
                metrics_enabled=True
            )
        )

        # 🔹 Create FAQ Path - Connected to Lambda
        faq_resource = api.root.add_resource('faq')
        faq_with_id = faq_resource.add_resource('{question_id}')

        # Enable CORS on the FAQ endpoint - this automatically creates OPTIONS method
        faq_with_id.add_cors_preflight(
            allow_origins=['*'],
            allow_methods=['GET', 'OPTIONS'],
            allow_headers=['Content-Type', 'X-Amz-Date', 'Authorization', 'X-Api-Key'],
            max_age=Duration.days(1)
        )

        # Create Lambda Integration - This connects API Gateway to Lambda
        faq_integration = apigw.LambdaIntegration(faq_lambda, proxy=True)

        # Add GET method with Lambda integration
        faq_with_id.add_method(
            'GET',
            faq_integration,
        )

        # Outputs
        CfnOutput(
            self, 'APIEndpoint',
            value=api.url,
            description='API Gateway endpoint URL for frontend integration'
        )

        CfnOutput(
            self, 'FAQEndpoint',
            value=f'{api.url}faq/{{question_id}}',
            description='FAQ endpoint: GET /faq/{question_id}'
        )

        CfnOutput(
            self, 'FAQLambdaArn',
            value=faq_lambda.function_arn,
            description='FAQ Lambda Function ARN'
        )

