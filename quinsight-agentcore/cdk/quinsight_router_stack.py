"""Defines the API Gateway routing structure for Quinsight Router."""
from pathlib import Path

from aws_cdk import (
    Stack,
    Tags,
    Duration,
    CfnOutput,
    BundlingOptions,
    RemovalPolicy,
    aws_apigateway as apigw,
    aws_lambda as lambda_,
    aws_dynamodb as dynamodb,
    aws_iam as iam,
    aws_logs as logs,
    aws_cloudwatch as cloudwatch,
    aws_cloudwatch_actions as cw_actions,
)
from constructs import Construct


class QuinsightRouterStackV2(Stack):
    """Stack V2 for FAQ Router with AgentCore HTTP invocation."""
    
    def __init__(
        self, 
        scope: Construct, 
        construct_id: str,
        viz_agent_endpoint_id: str = None,
        **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)
        
        # Apply tags for cost allocation and resource management (per AWS best practices)
        Tags.of(self).add("Environment", "development")
        Tags.of(self).add("Project", "Quinsight-BedrockAgent")
        Tags.of(self).add("Component", "Router")
        Tags.of(self).add("ManagedBy", "CDK")
        Tags.of(self).add("Version", "V2")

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
        
        # Pass viz agent runtime ID for AgentCore API invocation
        if viz_agent_endpoint_id:
            lambda_env['VIZ_AGENT_RUNTIME_ID'] = viz_agent_endpoint_id
        
        faq_lambda = lambda_.Function(
            self, 'FAQHandlerV2',
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler='faq_redshift_handler.lambda_handler',
            code=lambda_.Code.from_asset(
                str(lambda_dir),
                bundling=BundlingOptions(
                    image=lambda_.Runtime.PYTHON_3_12.bundling_image,
                    command=[
                        'bash', '-c',
                        'pip install -r requirements.txt -t /asset-output && ' +
                        'cp -r *.py /asset-output/'
                    ]
                )
            ),
            timeout=Duration.seconds(300),  # 5 minutes to allow for Redshift + viz agent
            environment=lambda_env,
            insights_version=lambda_.LambdaInsightsVersion.VERSION_1_0_229_0,  # Enable Lambda Insights (per AWS best practices)
            log_retention=logs.RetentionDays.ONE_MONTH,  # 30-day log retention (per AWS best practices)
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
        
        # Grant Bedrock AgentCore permissions to invoke viz agent runtime
        if viz_agent_endpoint_id:
            faq_lambda.add_to_role_policy(iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    'bedrock-agentcore:InvokeAgentRuntime',
                    'bedrock-agentcore:GetRuntime'
                ],
                resources=[
                    f'arn:aws:bedrock-agentcore:{self.region}:{self.account}:runtime/{viz_agent_endpoint_id}',
                    f'arn:aws:bedrock-agentcore:{self.region}:{self.account}:runtime/*'
                ]
            ))

        # 🔹 Create API Gateway V2
        api = apigw.RestApi(
            self, 'QuinsightRouterAPIV2',
            rest_api_name='Quinsight Router API V2',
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

        # CloudWatch Alarms (per AWS best practices)
        # Alarm on Lambda errors
        error_alarm = cloudwatch.Alarm(
            self, 'FAQLambdaErrorAlarm',
            metric=faq_lambda.metric_errors(
                statistic='Sum',
                period=Duration.minutes(5),
            ),
            threshold=5,  # Alert if 5+ errors in 5 minutes
            evaluation_periods=1,
            alarm_description='FAQ Lambda V2 has high error rate',
            alarm_name='FAQ-Lambda-V2-Errors',
            treat_missing_data=cloudwatch.TreatMissingData.NOT_BREACHING,
        )
        
        # Alarm on Lambda duration (latency)
        duration_alarm = cloudwatch.Alarm(
            self, 'FAQLambdaDurationAlarm',
            metric=faq_lambda.metric_duration(
                statistic='Average',
                period=Duration.minutes(5),
            ),
            threshold=20000,  # Alert if avg > 20 seconds
            evaluation_periods=2,
            alarm_description='FAQ Lambda V2 has high latency',
            alarm_name='FAQ-Lambda-V2-Duration',
            treat_missing_data=cloudwatch.TreatMissingData.NOT_BREACHING,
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

