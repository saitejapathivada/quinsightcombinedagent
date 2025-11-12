"""Defines the API Gateway routing structure for Quinsight Router."""
from pathlib import Path
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import (
    Stack,
    Duration,
    CfnOutput,
    RemovalPolicy,
    aws_apigateway as apigw,
    aws_lambda as lambda_,
    aws_dynamodb as dynamodb,
    aws_iam as iam,
)
from constructs import Construct


class QuinsightFAQStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # 📊 Create DynamoDB table to store FAQ SQL templates
        faq_table = dynamodb.Table(
            self,
            'FaqQueryTable',
            table_name='quinsight_faq_queries',
            partition_key=dynamodb.Attribute(
                name='question_id',
                type=dynamodb.AttributeType.STRING,
            ),
            removal_policy=RemovalPolicy.DESTROY,  # Change to RETAIN for production
            point_in_time_recovery=True,
        )

        # 🔹 Create FAQ Lambda Function (queries DynamoDB + Redshift)
        project_root = Path(__file__).resolve().parents[1]
        lambda_dir = project_root / 'lambda'

        faq_lambda = lambda_.Function(
            self, 'FAQLambda',
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler='faq_redshift_handler.lambda_handler',
            code=lambda_.Code.from_asset(str(lambda_dir)),
            timeout=Duration.seconds(300),  # 5 minutes to allow for Redshift Lambda invocation
            environment={
                'FAQ_TABLE': faq_table.table_name,
                'REDSHIFT_WORKGROUP': 'quinstreet-redshift-serverless-workgroup',
                'REDSHIFT_DATABASE': 'dev'
            }
        )

        # Grant DynamoDB permissions
        faq_table.grant_read_write_data(faq_lambda)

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

        # Create Lambda Integration - This connects API Gateway to Lambda
        faq_integration = apigw.LambdaIntegration(faq_lambda, proxy=True)

        # Add GET method with Lambda integration
        faq_with_id.add_method(
            'GET',
            faq_integration,
        )

        # Outputs for FAQ flow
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

        # ------------------------------------------------------------------
        # 🔹 List Questions API (migrated from QuestionsListStack)
        # ------------------------------------------------------------------
        list_questions_lambda = lambda_.Function(
            self, 'ListQuestionsHandler',
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler='list_questions_handler.lambda_handler',
            code=lambda_.Code.from_asset(str(lambda_dir)),
            timeout=Duration.seconds(30),
            environment={
                'FAQ_TABLE': faq_table.table_name,
            },
        )

        faq_table.grant_read_data(list_questions_lambda)

        list_api = apigw.RestApi(
            self, 'QuestionsListAPI',
            rest_api_name='Quinsight Questions List API',
            description='API for listing all questions from DynamoDB',
            deploy_options=apigw.StageOptions(
                stage_name='dev',
                tracing_enabled=True,
                metrics_enabled=True,
            ),
        )

        api_resource = list_api.root.add_resource('api')
        queries_resource = api_resource.add_resource('queries')
        faq_list_resource = queries_resource.add_resource('faq')

        faq_list_resource.add_cors_preflight(
            allow_origins=['*'],
            allow_methods=['GET', 'OPTIONS'],
            allow_headers=[
                'Content-Type',
                'X-Amz-Date',
                'Authorization',
                'X-Api-Key',
            ],
            max_age=Duration.days(1),
        )

        list_questions_integration = apigw.LambdaIntegration(
            list_questions_lambda,
            proxy=True,
        )

        faq_list_resource.add_method(
            'GET',
            list_questions_integration,
        )

        # Outputs for list questions flow
        CfnOutput(
            self, 'QuestionsAPIEndpoint',
            value=list_api.url,
            description='API Gateway endpoint URL for questions list API',
        )

        CfnOutput(
            self, 'QuestionsEndpoint',
            value=f'{list_api.url}api/queries/faq',
            description='Questions list endpoint: GET /api/queries/faq',
        )

        CfnOutput(
            self, 'ListQuestionsLambdaArn',
            value=list_questions_lambda.function_arn,
            description='List Questions Lambda Function ARN',
        )

