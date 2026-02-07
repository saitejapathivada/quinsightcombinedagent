"""
API Stack V2 - Standalone REST APIs for Frontend

Creates:
1. API Gateway REST API for public endpoints (V2)
2. List Questions Lambda (GET /questions) (V2)
3. Azure AD JWT Authorizer Lambda (validates Azure AD tokens) (V2)
4. Future: More standalone APIs as needed

This stack is for testing model optimization without affecting production stacks.
"""

import json
from pathlib import Path
from aws_cdk import (
    Stack,
    Duration,
    CfnOutput,
    RemovalPolicy,
    aws_apigateway as apigw,
    aws_lambda as lambda_,
    aws_dynamodb as dynamodb,
    aws_logs as logs,
    aws_iam as iam,
)
from constructs import Construct


class QuinstreetAPIStackV2(Stack):
    """API Stack V2 for standalone REST APIs (testing model optimization)."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        faq_table_name: str,
        saved_queries_table_name: str,
        recent_queries_table_name: str,
        feedback_table_name: str,
        agentcore_endpoint: str = "",
        agentcore_runtime_arn: str = "",
        **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # ========================================
        # Load Azure AD Configuration
        # ========================================
        config_path = Path(__file__).parent.parent.parent / "env" / "dev.json"
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        azure_ad_config = config.get("azure_ad", {})
        azure_ad_enabled = azure_ad_config.get("enabled", False)
        azure_tenant_id = azure_ad_config.get("tenant_id", "")
        azure_client_id = azure_ad_config.get("client_id", "")

        # Import DynamoDB tables from Runtime stack V2 by name
        faq_table = dynamodb.Table.from_table_name(
            self,
            "ImportedFAQTable",
            table_name=faq_table_name
        )

        saved_queries_table = dynamodb.Table.from_table_name(
            self,
            "ImportedSavedQueriesTable",
            table_name=saved_queries_table_name
        )

        recent_queries_table = dynamodb.Table.from_table_name(
            self,
            "ImportedRecentQueriesTable",
            table_name=recent_queries_table_name
        )

        feedback_table = dynamodb.Table.from_table_name(
            self,
            "ImportedFeedbackTable",
            table_name=feedback_table_name
        )

        # ========================================
        # Role Mappings from Config
        # ========================================
        role_mappings = config.get("role_mappings", {})
        role_mappings_json = json.dumps(role_mappings)

        # V2 naming
        api_name = "Quinstreet Analytics API V2"
        lambda_name = "quinstreet-list-questions-v2"
        api_endpoint_export = "QuinstreetAPIEndpointV2"
        questions_endpoint_export = "QuestionsEndpointV2"

        # ========================================
        # API Gateway REST API (V2)
        # ========================================
        api = apigw.RestApi(
            self,
            "QuinstreetAPI",
            rest_api_name=api_name,
            description="REST API for Quinstreet Analytics Platform frontend (V2)",
            deploy_options=apigw.StageOptions(
                stage_name="prod",
                tracing_enabled=True,
                metrics_enabled=True,
                throttling_rate_limit=100,
                throttling_burst_limit=200,
            ),
            default_cors_preflight_options=apigw.CorsOptions(
                allow_origins=apigw.Cors.ALL_ORIGINS,
                allow_methods=apigw.Cors.ALL_METHODS,
                allow_headers=["Content-Type", "X-Amz-Date", "Authorization", "X-Api-Key"],
                max_age=Duration.days(1),
            ),
        )

        # ========================================
        # List Questions Lambda (V2)
        # ========================================
        list_questions_lambda = lambda_.Function(
            self,
            "ListQuestionsLambda",
            function_name=lambda_name,
            runtime=lambda_.Runtime.PYTHON_3_12,
            architecture=lambda_.Architecture.ARM_64,
            code=lambda_.Code.from_asset(
                str(Path(__file__).parent.parent.parent / "lambda"),
                exclude=["*.pyc", "__pycache__", "*.md", "faq_redshift_handler.py", "azure_ad_authorizer.py"]
            ),
            handler="list_questions_handler.lambda_handler",
            timeout=Duration.seconds(30),
            memory_size=256,
            environment={
                "FAQ_TABLE_NAME": faq_table.table_name,
                "ROLE_MAPPINGS_JSON": role_mappings_json,
            },
            log_retention=logs.RetentionDays.ONE_WEEK,
        )

        faq_table.grant_read_data(list_questions_lambda)

        # ========================================
        # Azure AD JWT Authorizer Lambda (V2)
        # ========================================
        authorizer = None
        
        if azure_ad_enabled and azure_tenant_id and azure_client_id:
            azure_discovery_url = f"https://login.microsoftonline.com/{azure_tenant_id}/.well-known/openid-configuration"
            azure_api_audience = f"api://{azure_client_id}"
            
            import shutil
            import subprocess
            import sys
            
            authorizer_layer = None
            layer_bundle_dir = Path(__file__).parent / "cdk.out" / "authorizer-layer-bundle-v2"
            
            try:
                layer_python_dir = layer_bundle_dir / "python"
                
                if layer_bundle_dir.exists():
                    shutil.rmtree(layer_bundle_dir)
                layer_bundle_dir.mkdir(parents=True, exist_ok=True)
                layer_python_dir.mkdir(parents=True, exist_ok=True)
                
                docker_image = "public.ecr.aws/lambda/python:3.12-arm64"
                
                print(f"[PyJWT Layer V2] Installing PyJWT using Docker image: {docker_image}")
                
                temp_requirements = layer_bundle_dir / "requirements_temp.txt"
                with open(temp_requirements, 'w') as f:
                    f.write("PyJWT[crypto]>=2.8.0\n")
                
                result = subprocess.run(
                    [
                        "docker", "run", "--rm",
                        "--entrypoint", "/bin/sh",
                        "-v", f"{layer_bundle_dir.absolute()}:/var/task",
                        "-w", "/var/task",
                        docker_image,
                        "-c", "pip install -r requirements_temp.txt -t python --no-cache-dir"
                    ],
                    capture_output=True,
                    text=True,
                    timeout=300
                )
                
                if temp_requirements.exists():
                    temp_requirements.unlink()
                
                if result.returncode == 0:
                    jwt_path = layer_python_dir / "jwt"
                    if jwt_path.exists():
                        authorizer_layer = lambda_.LayerVersion(
                            self,
                            "PyJWTLayer",
                            code=lambda_.Code.from_asset(str(layer_bundle_dir)),
                            compatible_runtimes=[lambda_.Runtime.PYTHON_3_12],
                            compatible_architectures=[lambda_.Architecture.ARM_64],
                            description="PyJWT library for Azure AD JWT validation (V2)"
                        )
                        print("[PyJWT Layer V2] Layer created successfully")
                    else:
                        raise Exception("PyJWT not found in layer after installation")
                else:
                    raise Exception(f"Docker install failed: {result.stderr}")
                    
            except FileNotFoundError:
                print("[PyJWT Layer V2] WARNING: Docker not found. Lambda Layer will not be created.")
                authorizer_layer = None
            except subprocess.TimeoutExpired:
                print("[PyJWT Layer V2] WARNING: Docker install timed out. Lambda Layer will not be created.")
                authorizer_layer = None
            except Exception as e:
                print(f"[PyJWT Layer V2] WARNING: Failed to create Lambda layer: {e}")
                authorizer_layer = None
            
            authorizer_lambda_dir = Path(__file__).parent.parent.parent / "lambda"
            authorizer_source = authorizer_lambda_dir / "azure_ad_authorizer.py"
            
            authorizer_bundle_dir = Path(__file__).parent / "cdk.out" / "authorizer-lambda-bundle-v2"
            
            if authorizer_bundle_dir.exists():
                shutil.rmtree(authorizer_bundle_dir)
            authorizer_bundle_dir.mkdir(parents=True, exist_ok=True)
            
            shutil.copy2(authorizer_source, authorizer_bundle_dir / "azure_ad_authorizer.py")
            
            layer_list = [authorizer_layer] if authorizer_layer else []
            
            authorizer_lambda = lambda_.Function(
                self,
                "AzureADAuthorizer",
                function_name=f"{lambda_name}-authorizer",
                runtime=lambda_.Runtime.PYTHON_3_12,
                architecture=lambda_.Architecture.ARM_64,
                handler="azure_ad_authorizer.lambda_handler",
                code=lambda_.Code.from_asset(str(authorizer_bundle_dir)),
                layers=layer_list,
                timeout=Duration.seconds(10),
                memory_size=256,
                environment={
                    "AZURE_DISCOVERY_URL": azure_discovery_url,
                    "AZURE_ALLOWED_AUDIENCES": json.dumps([azure_client_id, azure_api_audience])
                },
                log_retention=logs.RetentionDays.ONE_WEEK,
            )
            
            authorizer = apigw.TokenAuthorizer(
                self,
                "AzureADTokenAuthorizer",
                handler=authorizer_lambda,
                identity_source="method.request.header.Authorization",
                results_cache_ttl=Duration.minutes(5),
            )

        # ========================================
        # API Gateway Integration
        # ========================================
        questions_resource = api.root.add_resource("questions")
        
        questions_integration = apigw.LambdaIntegration(
            list_questions_lambda,
            proxy=True,
        )

        method_options = {}
        if authorizer:
            method_options["authorizer"] = authorizer
        
        questions_resource.add_method(
            "GET",
            questions_integration,
            **method_options
        )

        # ========================================
        # Saved Queries Lambda (V2)
        # ========================================
        saved_queries_lambda = lambda_.Function(
            self,
            "SavedQueriesLambda",
            function_name="quinstreet-saved-queries-v2",
            runtime=lambda_.Runtime.PYTHON_3_12,
            architecture=lambda_.Architecture.ARM_64,
            code=lambda_.Code.from_asset(
                str(Path(__file__).parent.parent.parent / "lambda"),
                exclude=["*.pyc", "__pycache__", "*.md"]
            ),
            handler="saved_queries_handler.lambda_handler",
            timeout=Duration.seconds(30),
            memory_size=256,
            environment={
                "SAVED_QUERIES_TABLE_NAME": saved_queries_table.table_name,
                "ROLE_MAPPINGS_JSON": role_mappings_json,
                "MAX_SAVED_QUERIES": "100",
            },
            log_retention=logs.RetentionDays.ONE_WEEK,
        )

        saved_queries_table.grant_read_write_data(saved_queries_lambda)

        # ========================================
        # Recent Queries Lambda (V2)
        # ========================================
        recent_queries_lambda = lambda_.Function(
            self,
            "RecentQueriesLambda",
            function_name="quinstreet-recent-queries-v2",
            runtime=lambda_.Runtime.PYTHON_3_12,
            architecture=lambda_.Architecture.ARM_64,
            code=lambda_.Code.from_asset(
                str(Path(__file__).parent.parent.parent / "lambda"),
                exclude=["*.pyc", "__pycache__", "*.md"]
            ),
            handler="recent_queries_handler.lambda_handler",
            timeout=Duration.seconds(30),
            memory_size=256,
            environment={
                "RECENT_QUERIES_TABLE_NAME": recent_queries_table.table_name,
                "ROLE_MAPPINGS_JSON": role_mappings_json,
                "MAX_RECENT_QUERIES": "25",
            },
            log_retention=logs.RetentionDays.ONE_WEEK,
        )

        recent_queries_table.grant_read_write_data(recent_queries_lambda)

        # ========================================
        # Saved Queries API Routes
        # ========================================
        saved_queries_resource = api.root.add_resource("saved-queries")
        saved_queries_integration = apigw.LambdaIntegration(
            saved_queries_lambda,
            proxy=True,
        )

        saved_queries_resource.add_method("GET", saved_queries_integration, **method_options)
        saved_queries_resource.add_method("POST", saved_queries_integration, **method_options)

        # Saved Query by ID Resource
        saved_query_resource = saved_queries_resource.add_resource("{question_id}")
        saved_query_resource.add_method("DELETE", saved_queries_integration, **method_options)

        # ========================================
        # Recent Queries API Routes
        # ========================================
        recent_queries_resource = api.root.add_resource("recent-queries")
        recent_queries_integration = apigw.LambdaIntegration(
            recent_queries_lambda,
            proxy=True,
        )

        recent_queries_resource.add_method("GET", recent_queries_integration, **method_options)
        recent_queries_resource.add_method("POST", recent_queries_integration, **method_options)

        # Recent Query Execute Resource
        recent_query_execute_resource = recent_queries_resource.add_resource("{question_id}").add_resource("execute")
        recent_query_execute_resource.add_method("POST", recent_queries_integration, **method_options)

        # ========================================
        # Feedback Lambda (V2)
        # ========================================
        feedback_lambda = lambda_.Function(
            self,
            "FeedbackLambda",
            function_name="quinstreet-feedback-v2",
            runtime=lambda_.Runtime.PYTHON_3_12,
            architecture=lambda_.Architecture.ARM_64,
            code=lambda_.Code.from_asset(
                str(Path(__file__).parent.parent.parent / "lambda"),
                exclude=["*.pyc", "__pycache__", "*.md"]
            ),
            handler="feedback_handler.lambda_handler",
            timeout=Duration.seconds(30),
            memory_size=2048,
            environment={
                "FEEDBACK_TABLE_NAME": feedback_table.table_name,
                "ROLE_MAPPINGS_JSON": role_mappings_json,
            },
            log_retention=logs.RetentionDays.ONE_WEEK,
        )

        feedback_table.grant_read_write_data(feedback_lambda)

        # ========================================
        # Feedback API Routes
        # ========================================
        feedback_resource = api.root.add_resource("feedback")
        feedback_integration = apigw.LambdaIntegration(
            feedback_lambda,
            proxy=True,
        )

        feedback_resource.add_method("POST", feedback_integration, **method_options)

        # Feedback by ID Resource
        feedback_item_resource = feedback_resource.add_resource("{feedback_id}")
        feedback_item_resource.add_method("PUT", feedback_integration, **method_options)
        feedback_item_resource.add_method("DELETE", feedback_integration, **method_options)

        # ========================================
        # Infrastructure Spend Lambda (V2)
        # ========================================
        infrastructure_spend_lambda = lambda_.Function(
            self,
            "InfrastructureSpendLambda",
            function_name=f"{lambda_name}-infrastructure-spend",
            runtime=lambda_.Runtime.PYTHON_3_12,
            architecture=lambda_.Architecture.ARM_64,
            code=lambda_.Code.from_asset(
                str(Path(__file__).parent.parent.parent / "lambda"),
                exclude=["*.pyc", "__pycache__", "*.md", "faq_redshift_handler.py", "azure_ad_authorizer.py"]
            ),
            handler="infrastructure_spend_handler.lambda_handler",
            timeout=Duration.seconds(30),
            memory_size=256,
            log_retention=logs.RetentionDays.ONE_WEEK,
        )

        # Grant Cost Explorer API permissions
        # Reference: https://docs.aws.amazon.com/cost-management/latest/userguide/ce-api.html
        # Best practice: Create unique role with minimal required permissions
        infrastructure_spend_lambda.add_to_role_policy(
            iam.PolicyStatement(
                sid="CostExplorerReadOnlyAccess",
                effect=iam.Effect.ALLOW,
                actions=[
                    "ce:GetCostAndUsage",  # Primary API for cost data
                    "ce:GetDimensionValues",  # Get dimension values (service names, etc.)
                ],
                resources=["*"],  # Cost Explorer doesn't support resource-level permissions
            )
        )

        # ========================================
        # Infrastructure Spend API Route
        # ========================================
        infrastructure_spend_resource = api.root.add_resource("infrastructure-spend")
        infrastructure_spend_integration = apigw.LambdaIntegration(
            infrastructure_spend_lambda,
            proxy=True,
        )

        # Use the same method_options (includes Azure AD authorizer if enabled)
        # method_options is already defined above (line ~259-261) and includes authorizer
        infrastructure_spend_resource.add_method(
            "GET",
            infrastructure_spend_integration,
            **method_options  # Reuses the same authorizer configuration as other endpoints
        )

        # ========================================
        # AgentCore Proxy Lambda (V2)
        # Proxies frontend requests to AgentCore with SigV4 signing
        # ========================================
        if agentcore_endpoint and agentcore_runtime_arn:
            proxy_lambda = lambda_.Function(
                self,
                "AgentCoreProxyLambda",
                function_name="quinstreet-agentcore-proxy-v2",
                runtime=lambda_.Runtime.PYTHON_3_12,
                architecture=lambda_.Architecture.ARM_64,
                code=lambda_.Code.from_asset(
                    str(Path(__file__).parent.parent.parent / "lambda"),
                    exclude=["*.pyc", "__pycache__", "*.md",
                             "faq_redshift_handler.py", "azure_ad_authorizer.py",
                             "query_exec_redshift_handler.py"]
                ),
                handler="agentcore_proxy_handler.lambda_handler",
                timeout=Duration.minutes(5),
                memory_size=512,
                environment={
                    "AGENTCORE_ENDPOINT": agentcore_endpoint,
                },
                log_retention=logs.RetentionDays.ONE_WEEK,
            )

            # Grant permission to invoke the AgentCore runtime
            proxy_lambda.add_to_role_policy(
                iam.PolicyStatement(
                    sid="InvokeAgentCoreRuntime",
                    effect=iam.Effect.ALLOW,
                    actions=[
                        "bedrock-agentcore:InvokeRuntime",
                        "bedrock-agentcore:Invoke",
                    ],
                    resources=[
                        agentcore_runtime_arn,
                        f"{agentcore_runtime_arn}/*",
                        f"arn:aws:bedrock-agentcore:{self.region}:{self.account}:runtime/*",
                    ],
                )
            )

            # Create Function URL (public, no auth needed from frontend)
            proxy_function_url = proxy_lambda.add_function_url(
                auth_type=lambda_.FunctionUrlAuthType.NONE,
                cors=lambda_.FunctionUrlCorsOptions(
                    allowed_origins=["*"],
                    allowed_methods=[lambda_.HttpMethod.ALL],
                    allowed_headers=["*"],
                    max_age=Duration.hours(1),
                ),
            )

            CfnOutput(
                self,
                "AgentCoreProxyUrl",
                value=proxy_function_url.url,
                description="Lambda Function URL for AgentCore proxy (V2)",
                export_name="AgentCoreProxyUrlV2",
            )

        # ========================================
        # Outputs (V2 exports)
        # ========================================
        CfnOutput(
            self,
            "APIEndpoint",
            value=api.url,
            description="API Gateway endpoint URL (V2)",
            export_name=api_endpoint_export,
        )

        CfnOutput(
            self,
            "QuestionsEndpoint",
            value=f"{api.url}questions",
            description="Questions list endpoint: GET /questions (V2)",
            export_name=questions_endpoint_export,
        )
