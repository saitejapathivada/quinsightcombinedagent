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
    Tags,
    CfnOutput,
    aws_ecr_assets as ecr_assets,
    aws_iam as iam,
    aws_logs as logs,
    aws_bedrockagentcore as bedrockagentcore,
    aws_lambda as lambda_,
    aws_events as events,
    aws_events_targets as targets,
    RemovalPolicy,
    Duration
)
from constructs import Construct


class VizAgentStackV2(Stack):
    """
    CDK Stack for Visualization Agent V2 - Bedrock AgentCore Runtime.
    
    Deploys the visualization agent as a containerized Bedrock AgentCore runtime
    with optimizations for performance and reliability.
    """

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)
        
        # Apply resource tags for management and cost allocation
        Tags.of(self).add("Environment", "development")
        Tags.of(self).add("Project", "Quinsight-BedrockAgent")
        Tags.of(self).add("Component", "VizAgent")
        Tags.of(self).add("ManagedBy", "CDK")
        Tags.of(self).add("Version", "V2")

        # Load agent configuration
        config_path = Path(__file__).parent.parent / 'config' / 'agents' / 'viz.yaml'
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)

        agent_name = config['name']
        runtime_name = f"{agent_name}_runtime_v2"  # V2 suffix for separate runtime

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

        # Grant ECR permissions for AgentCore to pull Docker image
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

        # Grant Bedrock model access (including inference profiles)
        execution_role.add_to_policy(iam.PolicyStatement(
            effect=iam.Effect.ALLOW,
            actions=['bedrock:InvokeModel', 'bedrock:InvokeModelWithResponseStream'],
            resources=[
                f'arn:aws:bedrock:{self.region}::foundation-model/{config["model"]["id"]}',
                f'arn:aws:bedrock:{self.region}:{self.account}:inference-profile/*',
                f'arn:aws:bedrock:*::foundation-model/*'  # Allow all foundation models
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
        # Per AWS Support: Container must expose HTTP endpoint on specified port
        # Container EXPOSE 8080 in Dockerfile tells AgentCore which port to use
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
            description=f'Visualization Agent Runtime for FAQ path - HTTP Server',
            environment_variables=env_vars
        )

        runtime.node.add_dependency(docker_image.repository)
        runtime.node.add_dependency(execution_role)  # Ensure role is fully created before runtime

        # Note: AgentCore creates CloudWatch log groups automatically
        # Pattern: /aws/bedrock-agentcore/runtimes/{runtime-id}-{endpoint}-DEFAULT
        # No manual log group creation needed

        # Create Runtime Endpoint V2 (Production)
        endpoint = bedrockagentcore.CfnRuntimeEndpoint(
            self,
            'VizAgentProductionEndpointV2',
            name=f'{runtime_name}_prod_endpoint',
            agent_runtime_id=runtime.attr_agent_runtime_id
        )

        # Container warming Lambda to prevent cold starts
        # Invokes the runtime periodically to keep container warm
        warmer_lambda = lambda_.Function(
            self, 'VizAgentWarmer',
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler='index.handler',
            code=lambda_.Code.from_inline(f'''
import boto3
import json

def handler(event, context):
    """Keep viz agent container warm through periodic invocation."""
    try:
        client = boto3.client('bedrock-agentcore', region_name='us-west-2')
        
        response = client.invoke_agent_runtime(
            agentRuntimeArn='{runtime.attr_agent_runtime_arn}',
            runtimeSessionId='warmup-session',
            payload=json.dumps({{"action": "warmup", "result": []}}).encode('utf-8')
        )
        
        print("Container warmed successfully")
        return {{'statusCode': 200, 'body': 'Container warm'}}
    except Exception as e:
        print(f"Warmup failed: {{e}}")
        return {{'statusCode': 500, 'body': str(e)}}
'''),
            timeout=Duration.seconds(30),
            memory_size=128
        )
        
        # Grant permission to invoke runtime
        warmer_lambda.add_to_role_policy(iam.PolicyStatement(
            effect=iam.Effect.ALLOW,
            actions=['bedrock-agentcore:InvokeAgentRuntime'],
            resources=[runtime.attr_agent_runtime_arn]
        ))
        
        # Schedule warming every 4 minutes to prevent cold starts
        warming_rule = events.Rule(
            self, 'VizAgentWarmingRule',
            schedule=events.Schedule.rate(Duration.minutes(4)),
            description='Periodic container warmup for Viz Agent V2'
        )
        warming_rule.add_target(targets.LambdaFunction(warmer_lambda))
        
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

