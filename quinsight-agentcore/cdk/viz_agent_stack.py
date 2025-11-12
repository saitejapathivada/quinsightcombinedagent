"""
CDK Stack for Visualization Agent - Bedrock AgentCore Runtime

This stack deploys the visualization agent as a Bedrock AgentCore runtime
with access to Redshift via MCP tools.
"""
import yaml
from pathlib import Path
from typing import Any

from aws_cdk import (
    Stack,
    CfnOutput,
    aws_ecr_assets as ecr_assets,
    aws_iam as iam,
    aws_logs as logs,
    aws_bedrockagentcore as bedrockagentcore,
    RemovalPolicy,
    Duration
)
from constructs import Construct


class VizAgentStack(Stack):
    """Stack for deploying Visualization Agent as Bedrock AgentCore Runtime."""

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Load agent configuration
        config_path = Path(__file__).parent.parent / 'config' / 'agents' / 'viz.yaml'
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)

        agent_name = config['name']
        runtime_name = f"{agent_name}_runtime"

        # Create Docker image asset for viz agent
        agent_code_path = str(Path(__file__).parent.parent)
        
        docker_image = ecr_assets.DockerImageAsset(
            self,
            'VizAgentDockerImage',
            directory=agent_code_path,
            file='agents/viz/Dockerfile',
            exclude=[
                'cdk/*', 'cdk.out/*', 'config/*', 'env/*',
                'agents/metadata/*', 'agents/queryexec/*',
                'prompts/queryexec/*', 'prompts/metadata/*',
                '**/__pycache__', '**/*.pyc', '**/.venv',
                '**/node_modules', '**/.git', '*.md'
            ]
        )

        # Create IAM execution role for viz agent runtime
        execution_role = iam.Role(
            self,
            'VizAgentExecutionRole',
            assumed_by=iam.CompositePrincipal(
                iam.ServicePrincipal('bedrock.amazonaws.com'),
                iam.ServicePrincipal('bedrock-agentcore.amazonaws.com')
            ),
            description='Execution role for Visualization Agent runtime'
        )

        # Grant ECR permissions for BedrockAgentCore to pull Docker image
        # Based on AWS documentation and BedrockAgentCore requirements
        
        # Statement 1: ECR Auth and Image Download (requires * resource)
        execution_role.add_to_policy(iam.PolicyStatement(
            sid='AllowECRAuthAndImageDownload',
            effect=iam.Effect.ALLOW,
            actions=[
                'ecr:GetAuthorizationToken',
                'ecr:BatchGetImage',
                'ecr:GetDownloadUrlForLayer'
            ],
            resources=['*']
        ))
        
        # Statement 2: ECR Repository Read Access (specific repository)
        execution_role.add_to_policy(iam.PolicyStatement(
            sid='AllowECRRepositoryReadAccess',
            effect=iam.Effect.ALLOW,
            actions=[
                'ecr:BatchCheckLayerAvailability',
                'ecr:DescribeRepositories',
                'ecr:DescribeImages',
                'ecr:ListImages'
            ],
            resources=[
                f'arn:aws:ecr:{self.region}:{self.account}:repository/*'
            ]
        ))

        # Grant Bedrock model access
        execution_role.add_to_policy(iam.PolicyStatement(
            effect=iam.Effect.ALLOW,
            actions=['bedrock:InvokeModel', 'bedrock:InvokeModelWithResponseStream'],
            resources=[
                f'arn:aws:bedrock:{self.region}::foundation-model/{config["model"]["id"]}'
            ]
        ))

        # Grant Redshift Data API permissions (for MCP tool)
        execution_role.add_to_policy(iam.PolicyStatement(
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

        # Grant CloudWatch Logs permissions
        execution_role.add_to_policy(iam.PolicyStatement(
            effect=iam.Effect.ALLOW,
            actions=[
                'logs:CreateLogGroup',
                'logs:CreateLogStream',
                'logs:PutLogEvents'
            ],
            resources=[f'arn:aws:logs:{self.region}:{self.account}:log-group:/aws/bedrock/*']
        ))

        # Environment variables for the runtime
        env_vars = config.get('environment', {})
        env_vars['AGENT_NAME'] = agent_name

        # Create Bedrock AgentCore Runtime (L1 construct)
        # Using correct structure from CDK documentation
        runtime = bedrockagentcore.CfnRuntime(
            self,
            'VizAgentRuntime',
            agent_runtime_name=runtime_name,
            role_arn=execution_role.role_arn,
            agent_runtime_artifact=bedrockagentcore.CfnRuntime.AgentRuntimeArtifactProperty(
                container_configuration=bedrockagentcore.CfnRuntime.ContainerConfigurationProperty(
                    container_uri=docker_image.image_uri
                )
            ),
            network_configuration=bedrockagentcore.CfnRuntime.NetworkConfigurationProperty(
                network_mode='PUBLIC'  # Valid values: PUBLIC or VPC
            ),
            description=f'Visualization Agent Runtime for FAQ path',
            environment_variables=env_vars
        )

        runtime.node.add_dependency(docker_image.repository)
        runtime.node.add_dependency(execution_role)  # Ensure role is fully created before runtime

        # Create CloudWatch Log Group
        log_group = logs.LogGroup(
            self,
            'VizAgentLogGroup',
            log_group_name=f'/aws/bedrock/agentcore/runtime/{runtime_name}',
            removal_policy=RemovalPolicy.DESTROY,
            retention=logs.RetentionDays.ONE_WEEK
        )

        # Create Runtime Endpoint (Production)
        endpoint = bedrockagentcore.CfnRuntimeEndpoint(
            self,
            'VizAgentProductionEndpoint',
            name=f'{runtime_name}_prod_endpoint',
            agent_runtime_id=runtime.attr_agent_runtime_id
        )

        # Outputs
        CfnOutput(
            self,
            'VizAgentRuntimeId',
            value=runtime.attr_agent_runtime_id,
            description='Viz Agent Runtime ID'
        )

        CfnOutput(
            self,
            'VizAgentRuntimeArn',
            value=runtime.attr_agent_runtime_arn,
            description='Viz Agent Runtime ARN'
        )

        CfnOutput(
            self,
            'VizAgentEndpointArn',
            value=endpoint.attr_agent_runtime_endpoint_arn,
            description='Viz Agent Production Endpoint ARN'
        )
        
        CfnOutput(
            self,
            'VizAgentEndpointName',
            value=endpoint.name,
            description='Viz Agent Production Endpoint Name'
        )

        # Store runtime details for FAQ Lambda integration
        self.runtime_id = runtime.attr_agent_runtime_id
        self.runtime_arn = runtime.attr_agent_runtime_arn
        self.endpoint_arn = endpoint.attr_agent_runtime_endpoint_arn
        self.endpoint_id = endpoint.name  # Use name as identifier

