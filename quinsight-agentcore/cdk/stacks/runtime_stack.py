"""
Runtime Stack - Supervisor Agent + FAQ Lambda + DynamoDB

Creates:
1. DynamoDB table for FAQ queries
2. FAQ Lambda function (existing - tool for agent)
3. Bedrock AgentCore Runtime for Supervisor Agent
4. API Gateway with Cognito authorization
5. IAM roles and permissions

This is the main application stack.
Based on: https://github.com/aws-samples/sample-amazon-bedrock-agentcore-fullstack-webapp
"""

from pathlib import Path
from aws_cdk import (
    Stack,
    Duration,
    RemovalPolicy,
    CfnOutput,
    aws_dynamodb as dynamodb,
    aws_lambda as lambda_,
    aws_iam as iam,
    aws_apigateway as apigw,
    aws_ecr as ecr,
    aws_logs as logs,
)
from constructs import Construct


class AgentCoreRuntimeStack(Stack):
    """Runtime stack for Supervisor Agent and Lambda tools."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        ecr_repository: ecr.IRepository,
        **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # ========================================
        # DynamoDB Table for FAQ Cache
        # ========================================
        faq_table = dynamodb.Table(
            self,
            "FAQTable",
            table_name="quinstreet_query_cache",
            partition_key=dynamodb.Attribute(
                name="question_id",
                type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY,
            point_in_time_recovery=True,
        )

        # ========================================
        # FAQ Lambda Function (Tool for Supervisor)
        # ========================================
        faq_lambda = lambda_.Function(
            self,
            "FAQLambda",
            function_name="quinstreet-faq-handler",
            runtime=lambda_.Runtime.PYTHON_3_12,
            architecture=lambda_.Architecture.ARM_64,
            code=lambda_.Code.from_asset(
                str(Path(__file__).parent.parent.parent / "lambda"),
                exclude=["*.pyc", "__pycache__", "*.md"]
            ),
            handler="faq_redshift_handler.handler",
            timeout=Duration.seconds(60),
            memory_size=512,
            environment={
                "DYNAMODB_TABLE": faq_table.table_name,
                "REDSHIFT_WORKGROUP": "quinstreet-workgroup",  # TODO: Make configurable
                "REDSHIFT_DATABASE": "dev",
            },
            log_retention=logs.RetentionDays.ONE_WEEK,
        )

        # Grant permissions to FAQ Lambda
        faq_table.grant_read_data(faq_lambda)
        
        faq_lambda.add_to_role_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "redshift-data:ExecuteStatement",
                    "redshift-data:DescribeStatement",
                    "redshift-data:GetStatementResult",
                ],
                resources=["*"],  # TODO: Scope down to specific workgroup
            )
        )
        
        faq_lambda.add_to_role_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "redshift-serverless:GetCredentials",
                ],
                resources=["*"],  # TODO: Scope down to specific workgroup
            )
        )

        # ========================================
        # Bedrock AgentCore Runtime for Supervisor
        # ========================================
        
        # IAM role for AgentCore Runtime
        agentcore_role = iam.Role(
            self,
            "SupervisorAgentCoreRole",
            assumed_by=iam.CompositePrincipal(
                iam.ServicePrincipal("bedrock.amazonaws.com"),
                iam.ServicePrincipal("bedrock-agentcore.amazonaws.com")
            ),
            description="Execution role for Supervisor AgentCore Runtime",
        )

        # Grant permissions for AgentCore
        agentcore_role.add_to_policy(
            iam.PolicyStatement(
                sid="InvokeBedrockModels",
                effect=iam.Effect.ALLOW,
                actions=["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
                resources=[
                    f"arn:aws:bedrock:{self.region}::foundation-model/anthropic.claude-3-5-sonnet-20241022-v2:0",
                    f"arn:aws:bedrock:{self.region}::foundation-model/us.anthropic.claude-3-5-sonnet-20241022-v2:0",
                ],
            )
        )

        # Grant permission to invoke FAQ Lambda
        faq_lambda.grant_invoke(agentcore_role)

        # Grant ECR permissions for pulling Docker image
        ecr_repository.grant_pull(agentcore_role)

        # Grant CloudWatch Logs permissions
        agentcore_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "logs:CreateLogGroup",
                    "logs:CreateLogStream",
                    "logs:PutLogEvents",
                ],
                resources=[f"arn:aws:logs:{self.region}:{self.account}:log-group:/aws/bedrock/agentcore/*"],
            )
        )

        # NOTE: AgentCore Runtime creation via CDK is not yet fully supported
        # For now, create the runtime manually after stack deployment
        # Reference: https://docs.aws.amazon.com/bedrock/latest/userguide/agentcore-create.html
        
        # Manual creation command (will be in stack outputs):
        # aws bedrock-agentcore create-agent-runtime \
        #   --name quinstreet-supervisor \
        #   --model-id us.anthropic.claude-3-5-sonnet-20241022-v2:0 \
        #   --image-uri <ECR_URI> \
        #   --execution-role-arn <ROLE_ARN> \
        #   --environment Variables={FAQ_LAMBDA_ARN=<FAQ_LAMBDA_ARN>}

        # ========================================
        # API Gateway (No auth for now - will add Cognito later)
        # ========================================

        # API Gateway
        api = apigw.RestApi(
            self,
            "SupervisorAPI",
            rest_api_name="quinstreet-supervisor-api",
            description="Quinstreet Supervisor Agent API (No Auth - Dev Only)",
            deploy_options=apigw.StageOptions(
                stage_name="prod",
                logging_level=apigw.MethodLoggingLevel.INFO,
                data_trace_enabled=True,
            ),
            default_cors_preflight_options=apigw.CorsOptions(
                allow_origins=apigw.Cors.ALL_ORIGINS,
                allow_methods=apigw.Cors.ALL_METHODS,
                allow_headers=["Content-Type", "Authorization"],
            ),
        )

        # Lambda Proxy integration for AgentCore
        # This Lambda proxies requests to AgentCore Runtime HTTPS endpoint
        agentcore_proxy_lambda = lambda_.Function(
            self,
            "AgentCoreProxyLambda",
            function_name="quinstreet-agentcore-proxy",
            runtime=lambda_.Runtime.PYTHON_3_12,
            architecture=lambda_.Architecture.ARM_64,
            code=lambda_.Code.from_inline("""
import json
import boto3
import urllib3
import os

http = urllib3.PoolManager()

# AgentCore Runtime HTTPS endpoint (to be updated after runtime creation)
AGENTCORE_ENDPOINT = os.environ.get('AGENTCORE_ENDPOINT', '')

def handler(event, context):
    try:
        body = json.loads(event.get('body', '{}'))
        
        # If AgentCore endpoint is configured, use it
        if AGENTCORE_ENDPOINT:
            response = http.request(
                'POST',
                AGENTCORE_ENDPOINT,
                body=json.dumps(body).encode('utf-8'),
                headers={'Content-Type': 'application/json'}
            )
            
            return {
                'statusCode': response.status,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*',
                },
                'body': response.data.decode('utf-8')
            }
        
        # Fallback: Direct FAQ Lambda invocation for testing
        # This allows testing before AgentCore is set up
        else:
            lambda_client = boto3.client('lambda')
            response = lambda_client.invoke(
                FunctionName=os.environ['FAQ_LAMBDA_ARN'],
                InvocationType='RequestResponse',
                Payload=json.dumps({'question_id': body.get('question_id')})
            )
            
            payload_str = response['Payload'].read().decode('utf-8')
            
            return {
                'statusCode': 200,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*',
                },
                'body': payload_str
            }
    except Exception as e:
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
            },
            'body': json.dumps({'error': str(e)})
        }
"""),
            handler="index.handler",
            timeout=Duration.seconds(60),
            memory_size=512,
            environment={
                "FAQ_LAMBDA_ARN": faq_lambda.function_arn,
                "AGENTCORE_ENDPOINT": "",  # Will be updated after AgentCore creation
            },
            log_retention=logs.RetentionDays.ONE_WEEK,
        )

        # Grant invoke permission
        faq_lambda.grant_invoke(agentcore_proxy_lambda)

        # API Gateway endpoint (No authorization for now)
        supervisor_resource = api.root.add_resource("supervisor")
        supervisor_resource.add_method(
            "POST",
            apigw.LambdaIntegration(agentcore_proxy_lambda),
            authorization_type=apigw.AuthorizationType.NONE,
        )

        # Health check endpoint (no auth)
        health_resource = api.root.add_resource("health")
        health_resource.add_method(
            "GET",
            apigw.MockIntegration(
                integration_responses=[{
                    "statusCode": "200",
                    "responseTemplates": {
                        "application/json": '{"status": "healthy"}'
                    }
                }],
                request_templates={
                    "application/json": '{"statusCode": 200}'
                }
            ),
            method_responses=[{"statusCode": "200"}]
        )

        # ========================================
        # Outputs
        # ========================================
        CfnOutput(
            self,
            "FAQTableName",
            value=faq_table.table_name,
            description="DynamoDB table for FAQ queries",
            export_name="FAQTableName",
        )

        CfnOutput(
            self,
            "FAQLambdaArn",
            value=faq_lambda.function_arn,
            description="FAQ Lambda function ARN",
            export_name="FAQLambdaArn",
        )

        CfnOutput(
            self,
            "AgentCoreRoleArn",
            value=agentcore_role.role_arn,
            description="IAM role for AgentCore Runtime",
            export_name="SupervisorAgentCoreRoleArn",
        )

        CfnOutput(
            self,
            "ECRImageUri",
            value=f"{ecr_repository.repository_uri}:latest",
            description="Docker image URI for AgentCore",
            export_name="SupervisorAgentECRImageUri",
        )

        CfnOutput(
            self,
            "APIEndpoint",
            value=api.url,
            description="API Gateway endpoint",
            export_name="SupervisorAPIEndpoint",
        )

        CfnOutput(
            self,
            "SupervisorEndpoint",
            value=f"{api.url}supervisor",
            description="POST endpoint for Supervisor Agent",
            export_name="SupervisorAgentEndpoint",
        )

        CfnOutput(
            self,
            "ManualAgentCoreCreationCommand",
            value=f"""aws bedrock-agentcore create-agent-runtime --name quinstreet-supervisor --model-id us.anthropic.claude-3-5-sonnet-20241022-v2:0 --image-uri {ecr_repository.repository_uri}:latest --execution-role-arn {agentcore_role.role_arn} --environment Variables="{{FAQ_LAMBDA_ARN={faq_lambda.function_arn}}}" --region {self.region}""",
            description="Manual command to create AgentCore Runtime",
        )

