"""Defines the API Gateway routing structure for Quinsight Router."""
from pathlib import Path

from aws_cdk import (
    Stack,
    Duration,
    CfnOutput,
    aws_apigateway as apigw,
    aws_cognito as cognito,
    aws_lambda as lambda_,
    aws_dynamodb as dynamodb,
    aws_iam as iam,
)
from constructs import Construct


class QuinsightRouterStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Resolve Lambda code directory (Python functions packaged under quinsight-agentcore/lambda)
        repo_root = Path(__file__).resolve().parents[4]
        lambda_code_path = str(repo_root / 'lambda')

        # 🔐 Cognito User Pool (to integrate with Amplify)
        user_pool = cognito.UserPool(
            self, 'QuinsightUserPool',
            self_sign_up_enabled=False,
            sign_in_aliases=cognito.SignInAliases(email=True),
            user_pool_name='quinsight-user-pool'
        )

        authorizer = apigw.CognitoUserPoolsAuthorizer(
            self, 'APIAuthorizer',
            cognito_user_pools=[user_pool]
        )

        # 📊 Reference existing DynamoDB Table
        query_cache_table = dynamodb.Table.from_table_name(
            self, 'QueryCacheTable', 'quinstreet_query_cache'
        )

        # 🔹 Create Redshift Query Lambda Function
        redshift_query_lambda = lambda_.Function(
            self, 'RedshiftQueryHandler',
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler='redshift_query_handler.lambda_handler',
            code=lambda_.Code.from_asset(lambda_code_path),
            timeout=Duration.seconds(300),  # 5 minutes for Redshift queries
            environment={
                'REDSHIFT_WORKGROUP': 'quinstreet-redshift-serverless-workgroup',
                'REDSHIFT_DATABASE': 'dev'
            }
        )

        # Grant Redshift Data API permissions to Redshift Query Lambda
        redshift_query_lambda.add_to_role_policy(iam.PolicyStatement(
            effect=iam.Effect.ALLOW,
            actions=[
                'redshift-data:ExecuteStatement',
                'redshift-data:DescribeStatement',
                'redshift-data:GetStatementResult',
                'redshift-data:CancelStatement',
                'redshift-serverless:GetWorkgroup',
                'redshift-serverless:GetCredentials'  # Required for Serverless Redshift authentication
            ],
            resources=['*']
        ))

        # 🔹 Create FAQ Lambda Function
        faq_lambda = lambda_.Function(
            self, 'FAQHandler',
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler='faq_handler.lambda_handler',
            code=lambda_.Code.from_asset(lambda_code_path),
            timeout=Duration.seconds(300),  # 5 minutes to allow for Redshift Lambda invocation
            environment={
                'FAQ_TABLE': 'quinstreet_query_cache',
                'REDSHIFT_QUERY_LAMBDA_NAME': redshift_query_lambda.function_name
            }
        )

        # Grant DynamoDB permissions
        query_cache_table.grant_read_write_data(faq_lambda)

        # Grant FAQ Lambda permission to invoke Redshift Lambda
        redshift_query_lambda.grant_invoke(faq_lambda)
        
        # 🔹 Create API Gateway
        api = apigw.RestApi(
            self, 'QuinsightRouterAPI',
            rest_api_name='Quinsight Router API',
            description='Routes user queries from Amplify to FAQ and NL->SQL paths',
            deploy_options=apigw.StageOptions(
                stage_name='dev',
                tracing_enabled=True,
                metrics_enabled=True
            )
        )

        # 🔹 Create FAQ Path (Low Latency Lane) - Connected to Lambda
        faq_resource = api.root.add_resource('faq')

        # Create Lambda Integration - This connects API Gateway to Lambda
        faq_integration = apigw.LambdaIntegration(
            faq_lambda,
            proxy=True,  # Passes entire request to Lambda
            integration_responses=[apigw.IntegrationResponse(
                status_code='200',
                response_parameters={
                    'method.response.header.Access-Control-Allow-Origin': "'*'"
                }
            )]
        )

        # Add GET method with Lambda integration
        faq_resource.add_method(
            'GET', faq_integration,
            authorizer=authorizer,  # Cognito authorization happens before Lambda invocation
            authorization_type=apigw.AuthorizationType.COGNITO,
            method_responses=[apigw.MethodResponse(
                status_code='200',
                response_parameters={
                    'method.response.header.Access-Control-Allow-Origin': True
                }
            )]
        )

        # 🔹 Create NL->SQL Path (Research Based High Latency Lane)
        nl2sql_resource = api.root.add_resource('nl2sql')
        nl2sql_resource.add_method(
            'POST',
            apigw.MockIntegration(
                integration_responses=[apigw.IntegrationResponse(
                    status_code='200',
                    response_templates={
                        'application/json': '{"query": "$input.path(\'$.query\')", "sql_query": "Mock response - Lambda integration pending"}'
                    },
                    response_parameters={
                        'method.response.header.Content-Type': "'application/json'",
                        'method.response.header.Access-Control-Allow-Origin': "'*'"
                    }
                )]
            ),
            authorizer=authorizer,
            authorization_type=apigw.AuthorizationType.COGNITO,
            method_responses=[apigw.MethodResponse(
                status_code='200',
                response_parameters={
                    'method.response.header.Content-Type': True,
                    'method.response.header.Access-Control-Allow-Origin': True
                }
            )]
        )

        # 🔹 Create Redshift Path - Direct access to Redshift Lambda
        redshift_resource = api.root.add_resource('redshift')
        redshift_resource.add_method(
            'GET',
            apigw.LambdaIntegration(
                redshift_query_lambda,
                proxy=True,
                integration_responses=[apigw.IntegrationResponse(
                    status_code='200',
                    response_parameters={
                        'method.response.header.Access-Control-Allow-Origin': "'*'"
                    }
                )]
            ),
            authorizer=authorizer,
            authorization_type=apigw.AuthorizationType.COGNITO,
            method_responses=[apigw.MethodResponse(
                status_code='200',
                response_parameters={
                    'method.response.header.Access-Control-Allow-Origin': True
                }
            )]
        )

        # Outputs
        CfnOutput(
            self, 'APIEndpoint',
            value=api.url,
            description='API Gateway endpoint URL for frontend integration'
        )
        
        CfnOutput(
            self, 'NL2SQLEndpoint',
            value=f'{api.url}nl2sql',
            description='NL2SQL endpoint: POST /nl2sql'
        )

        CfnOutput(
            self, 'RedshiftEndpoint',
            value=f'{api.url}redshift',
            description='Redshift endpoint: GET /redshift'
        )
        
        CfnOutput(
            self, 'FAQEndpoint',
            value=f'{api.url}faq',
            description='FAQ endpoint: GET /faq'
        )
        
        CfnOutput(
            self, 'UserPoolId',
            value=user_pool.user_pool_id,
            description='Cognito User Pool ID for Amplify integration'
        )
        
        CfnOutput(
            self, 'FAQLambdaArn',
            value=faq_lambda.function_arn,
            description='FAQ Lambda Function ARN'
        )
        
        CfnOutput(
            self, 'RedshiftQueryLambdaArn',
            value=redshift_query_lambda.function_arn,
            description='Redshift Query Lambda Function ARN'
        )

