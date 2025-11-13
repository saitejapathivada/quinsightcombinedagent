"""
CDK Stack for Quinsight FAQ - Consolidated Stack

This stack deploys:
1. Visualization Agent as Bedrock AgentCore Runtime
2. FAQ Router Lambda and API Gateway
3. Questions List Lambda and API Gateway

Following the structure pattern from feature/FAQ-Path branch.
"""
import json
import yaml
from pathlib import Path
from typing import Any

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
    aws_ecr_assets as ecr_assets,
    aws_bedrockagentcore as bedrockagentcore,
    aws_events as events,
    aws_events_targets as targets,
)
from constructs import Construct


class QuinsightFAQStack(Stack):
    """
    Consolidated CDK Stack for Quinsight FAQ.
    
    Deploys all components in a single stack following FAQ-Path structure:
    - Viz Agent Runtime (Bedrock AgentCore)
    - FAQ Router API and Lambda
    - Questions List API and Lambda
    """

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)
        
        # Apply resource tags for management and cost allocation
        Tags.of(self).add("Environment", "development")
        Tags.of(self).add("Project", "Quinsight-BedrockAgent")
        Tags.of(self).add("Component", "VizAgent")
        Tags.of(self).add("ManagedBy", "CDK")

        # ------------------------------------------------------------------
        # 1. Visualization Agent Runtime (Bedrock AgentCore)
        # ------------------------------------------------------------------
        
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
                f'arn:aws:bedrock:{self.region}::foundation-model/{config["model"]["id"]}',
                f'arn:aws:bedrock:{self.region}:{self.account}:inference-profile/*',
                f'arn:aws:bedrock:*::foundation-model/*'
            ]
        ))

        # Grant Redshift Data API permissions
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

        # Create Bedrock AgentCore Runtime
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
                network_mode='PUBLIC'
            ),
            description=f'Visualization Agent Runtime - HTTP Server',
            environment_variables=env_vars
        )

        runtime.node.add_dependency(docker_image.repository)
        runtime.node.add_dependency(execution_role)

        # Create Runtime Endpoint
        endpoint = bedrockagentcore.CfnRuntimeEndpoint(
            self,
            'VizAgentProductionEndpoint',
            name=f'{runtime_name}_prod_endpoint',
            agent_runtime_id=runtime.attr_agent_runtime_id
        )

        # Container warming Lambda to prevent cold starts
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
        
        # Schedule warming every 4 minutes
        warming_rule = events.Rule(
            self, 'VizAgentWarmingRule',
            schedule=events.Schedule.rate(Duration.minutes(4)),
            description='Periodic container warmup for Viz Agent'
        )
        warming_rule.add_target(targets.LambdaFunction(warmer_lambda))

        # ------------------------------------------------------------------
        # 2. FAQ Router Lambda and API Gateway
        # ------------------------------------------------------------------
        
        # Reference existing DynamoDB Table
        query_cache_table = dynamodb.Table.from_table_name(
            self, 'QueryCacheTable', 'quinstreet_query_cache'
        )

        # Create FAQ Lambda Function
        project_root = Path(__file__).resolve().parents[1]
        lambda_dir = project_root / 'lambda'

        # Environment variables for FAQ Lambda
        lambda_env = {
            'FAQ_TABLE': 'quinstreet_query_cache',
            'REDSHIFT_WORKGROUP': 'quinstreet-redshift-serverless-workgroup',
            'REDSHIFT_DATABASE': 'dev',
            'VIZ_AGENT_RUNTIME_ID': endpoint.name
        }
        
        faq_lambda = lambda_.Function(
            self, 'FAQHandler',
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler='faq_redshift_handler.lambda_handler',
            code=lambda_.Code.from_asset(
                str(lambda_dir),
                bundling=BundlingOptions(
                    image=lambda_.Runtime.PYTHON_3_12.bundling_image,
                    command=[
                        'bash', '-c',
                        'pip install boto3>=1.35.0 botocore>=1.35.0 urllib3>=1.26.0 -t /asset-output && ' +
                        'cp -r *.py /asset-output/'
                    ]
                )
            ),
            timeout=Duration.seconds(300),
            environment=lambda_env,
            insights_version=lambda_.LambdaInsightsVersion.VERSION_1_0_229_0,
            log_retention=logs.RetentionDays.ONE_MONTH,
        )

        # Grant DynamoDB permissions
        query_cache_table.grant_read_data(faq_lambda)

        # Grant Redshift Data API permissions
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
        faq_lambda.add_to_role_policy(iam.PolicyStatement(
            effect=iam.Effect.ALLOW,
            actions=[
                'bedrock-agentcore:InvokeAgentRuntime',
                'bedrock-agentcore:GetRuntime'
            ],
            resources=[
                f'arn:aws:bedrock-agentcore:{self.region}:{self.account}:runtime/{endpoint.name}',
                f'arn:aws:bedrock-agentcore:{self.region}:{self.account}:runtime/*'
            ]
        ))

        # Create API Gateway for FAQ
        api = apigw.RestApi(
            self, 'QuinsightRouterAPI',
            rest_api_name='Quinsight Router API',
            description='Routes FAQ queries to Redshift and Viz Agent',
            deploy_options=apigw.StageOptions(
                stage_name='dev',
                tracing_enabled=True,
                metrics_enabled=True
            )
        )

        # Create FAQ Path
        faq_resource = api.root.add_resource('faq')
        faq_with_id = faq_resource.add_resource('{question_id}')

        # Enable CORS
        faq_with_id.add_cors_preflight(
            allow_origins=['*'],
            allow_methods=['GET', 'OPTIONS'],
            allow_headers=['Content-Type', 'X-Amz-Date', 'Authorization', 'X-Api-Key'],
            max_age=Duration.days(1)
        )

        # Create Lambda Integration
        faq_integration = apigw.LambdaIntegration(faq_lambda, proxy=True)

        # Add GET method
        faq_with_id.add_method(
            'GET',
            faq_integration,
        )

        # CloudWatch Alarms
        error_alarm = cloudwatch.Alarm(
            self, 'FAQLambdaErrorAlarm',
            metric=faq_lambda.metric_errors(
                statistic='Sum',
                period=Duration.minutes(5),
            ),
            threshold=5,
            evaluation_periods=1,
            alarm_description='FAQ Lambda has high error rate',
            alarm_name='FAQ-Lambda-Errors',
            treat_missing_data=cloudwatch.TreatMissingData.NOT_BREACHING,
        )
        
        duration_alarm = cloudwatch.Alarm(
            self, 'FAQLambdaDurationAlarm',
            metric=faq_lambda.metric_duration(
                statistic='Average',
                period=Duration.minutes(5),
            ),
            threshold=20000,
            evaluation_periods=2,
            alarm_description='FAQ Lambda has high latency',
            alarm_name='FAQ-Lambda-Duration',
            treat_missing_data=cloudwatch.TreatMissingData.NOT_BREACHING,
        )

        # ------------------------------------------------------------------
        # 3. Questions List Lambda and API Gateway
        # ------------------------------------------------------------------
        
        # Load environment configuration
        env_config = self._load_env_config()
        faq_table_name = env_config.get("faq_table_name", "quinstreet_query_cache")

        # Create List Questions Lambda Function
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

        # Grant DynamoDB scan permissions
        list_questions_lambda.add_to_role_policy(iam.PolicyStatement(
            effect=iam.Effect.ALLOW,
            actions=[
                'dynamodb:Scan',
                'dynamodb:GetItem',
                'dynamodb:Query'
            ],
            resources=[query_cache_table.table_arn]
        ))

        # Create API Gateway for Questions List
        list_api = apigw.RestApi(
            self, 'QuestionsListAPI',
            rest_api_name='Quinsight Questions List API',
            description='API for listing all questions from DynamoDB',
            deploy_options=apigw.StageOptions(
                stage_name='dev',
                tracing_enabled=True,
                metrics_enabled=True
            )
        )

        # Create Questions List Endpoint - /api/queries/faq
        api_resource = list_api.root.add_resource('api')
        queries_resource = api_resource.add_resource('queries')
        faq_list_resource = queries_resource.add_resource('faq')
        
        # Enable CORS
        faq_list_resource.add_cors_preflight(
            allow_origins=['*'],
            allow_methods=['GET', 'OPTIONS'],
            allow_headers=['Content-Type', 'X-Amz-Date', 'Authorization', 'X-Api-Key'],
            max_age=Duration.days(1)
        )
        
        list_questions_integration = apigw.LambdaIntegration(
            list_questions_lambda,
            proxy=True
        )

        # Add GET method
        faq_list_resource.add_method(
            'GET',
            list_questions_integration,
        )

        # ------------------------------------------------------------------
        # Outputs
        # ------------------------------------------------------------------
        
        # Viz Agent Runtime Outputs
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

        # FAQ Router Outputs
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

        # Questions List Outputs
        CfnOutput(
            self, 'QuestionsAPIEndpoint',
            value=list_api.url,
            description='API Gateway endpoint URL for questions list API'
        )

        CfnOutput(
            self, 'QuestionsEndpoint',
            value=f'{list_api.url}api/queries/faq',
            description='Questions list endpoint: GET /api/queries/faq'
        )

        CfnOutput(
            self, 'ListQuestionsLambdaArn',
            value=list_questions_lambda.function_arn,
            description='List Questions Lambda Function ARN'
        )

    def _load_env_config(self):
        """Load environment configuration from env file."""
        env_name = self.node.try_get_context('env') or 'dev'
        project_root = Path(__file__).resolve().parents[1]
        env_file = project_root / 'env' / f'{env_name}.json'

        if not env_file.exists():
            env_file = project_root / 'env' / 'dev.json'
            if not env_file.exists():
                return {"faq_table_name": "quinstreet_query_cache"}

        with open(env_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
            if not config:
                return {"faq_table_name": "quinstreet_query_cache"}
            return config

