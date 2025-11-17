"""
Runtime Stack - Supervisor Agent + FAQ Lambda + DynamoDB

Creates:
1. DynamoDB table for FAQ queries
2. FAQ Lambda function (tool for Supervisor agent)
3. Bedrock AgentCore Runtime for Supervisor Agent (direct HTTPS endpoint)
4. IAM roles and permissions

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
    aws_ecr as ecr,
    aws_logs as logs,
    aws_bedrockagentcore as bedrockagentcore,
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
            table_name="quinstreet_FAQ",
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
            handler="faq_redshift_handler.lambda_handler",
            timeout=Duration.seconds(60),
            memory_size=512,
            environment={
                "DYNAMODB_TABLE": faq_table.table_name,
                "REDSHIFT_WORKGROUP": "quinstreet-redshift-serverless-workgroup", 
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

        # Grant CloudWatch Logs permissions (matching AWS sample repo pattern)
        # https://github.com/aws-samples/sample-amazon-bedrock-agentcore-fullstack-webapp
        agentcore_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "logs:DescribeLogStreams",
                    "logs:CreateLogGroup",
                ],
                resources=[f"arn:aws:logs:{self.region}:{self.account}:log-group:/aws/bedrock-agentcore/runtimes/*"],
            )
        )
        
        agentcore_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=["logs:DescribeLogGroups"],
                resources=[f"arn:aws:logs:{self.region}:{self.account}:log-group:*"],
            )
        )
        
        agentcore_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "logs:CreateLogStream",
                    "logs:PutLogEvents",
                ],
                resources=[f"arn:aws:logs:{self.region}:{self.account}:log-group:/aws/bedrock-agentcore/runtimes/*:log-stream:*"],
            )
        )

        # ========================================
        # Create Bedrock AgentCore Runtime
        # ========================================
        
        # Create AgentCore Runtime using CDK construct
        # Note: agent_runtime_name must match pattern: [a-zA-Z][a-zA-Z0-9_]{0,47} (no hyphens!)
        supervisor_runtime = bedrockagentcore.CfnRuntime(
            self,
            "SupervisorAgentRuntime",
            agent_runtime_name="quinstreet_supervisor",
            role_arn=agentcore_role.role_arn,
            agent_runtime_artifact=bedrockagentcore.CfnRuntime.AgentRuntimeArtifactProperty(
                container_configuration=bedrockagentcore.CfnRuntime.ContainerConfigurationProperty(
                    container_uri=f"{ecr_repository.repository_uri}:latest"
                )
            ),
            network_configuration=bedrockagentcore.CfnRuntime.NetworkConfigurationProperty(
                network_mode='PUBLIC'
            ),
            protocol_configuration='HTTP',
            environment_variables={
                "FAQ_LAMBDA_ARN": faq_lambda.function_arn,
                "LOG_LEVEL": "INFO",  # Enable detailed logging
                "IMAGE_VERSION": "20251117-2240"  # Update this to force runtime refresh
            },
            description="Supervisor Agent Runtime for Quinstreet data analytics"
        )
        
        # Add dependency on ECR repository (image must exist)
        supervisor_runtime.node.add_dependency(ecr_repository)
        supervisor_runtime.node.add_dependency(agentcore_role)
        
        # Create Runtime Endpoint (provides HTTPS endpoint)
        # Note: Name must match pattern: ^[a-zA-Z][a-zA-Z0-9_]{0,47}$ (no hyphens!)
        supervisor_endpoint = bedrockagentcore.CfnRuntimeEndpoint(
            self,
            "SupervisorAgentEndpoint",
            name="quinstreet_supervisor_endpoint",
            agent_runtime_id=supervisor_runtime.attr_agent_runtime_id
        )
        
        supervisor_endpoint.node.add_dependency(supervisor_runtime)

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
            "AgentCoreRuntimeArn",
            value=supervisor_runtime.attr_agent_runtime_arn,
            description="AgentCore Runtime ARN",
            export_name="SupervisorAgentRuntimeArn",
        )

        CfnOutput(
            self,
            "AgentCoreRuntimeId",
            value=supervisor_runtime.attr_agent_runtime_id,
            description="AgentCore Runtime ID",
            export_name="SupervisorAgentRuntimeId",
        )

        CfnOutput(
            self,
            "AgentCoreRuntimeEndpointArn",
            value=supervisor_endpoint.attr_agent_runtime_endpoint_arn,
            description="AgentCore Runtime Endpoint ARN",
            export_name="SupervisorAgentEndpointArn",
        )

        CfnOutput(
            self,
            "AgentCoreRuntimeEndpointName",
            value=supervisor_endpoint.name,
            description="AgentCore Runtime Endpoint Name",
            export_name="SupervisorAgentEndpointName",
        )

        # Construct HTTPS endpoint URL (standard AgentCore pattern)
        # Format: https://bedrock-agentcore.{region}.amazonaws.com/runtime/{runtime-id}/endpoint/{endpoint-name}
        https_endpoint_url = f"https://bedrock-agentcore.{self.region}.amazonaws.com/runtime/{supervisor_runtime.attr_agent_runtime_id}/endpoint/{supervisor_endpoint.name}"
        
        CfnOutput(
            self,
            "SupervisorEndpoint",
            value=https_endpoint_url,
            description="Direct HTTPS endpoint for Supervisor Agent (POST requests here)",
            export_name="SupervisorAgentEndpoint",
        )

