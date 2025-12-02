"""
Infrastructure Stack - CodeBuild and ECR

Creates:
1. ECR repository for Supervisor agent Docker images
2. CodeBuild project to build and push Docker images (ARM64)
3. S3 bucket for build artifacts

This stack rarely changes.
Based on: https://github.com/aws-samples/sample-amazon-bedrock-agentcore-fullstack-webapp
"""

from aws_cdk import (
    Stack,
    Duration,
    RemovalPolicy,
    CfnOutput,
    aws_ecr as ecr,
    aws_codebuild as codebuild,
    aws_s3 as s3,
    aws_iam as iam,
    aws_logs as logs,
)
from constructs import Construct


class AgentCoreInfraStackV2(Stack):
    """Infrastructure stack for CodeBuild and ECR (V2)."""

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # ECR Repository for Supervisor agent images
        # Use stack name to determine repository name (V2/V4 stacks get suffix)
        repo_name = "quinstreet-supervisor-agent"
        if "V2" in construct_id:
            repo_name = "quinstreet-supervisor-agent-v2"
        elif "V4" in construct_id:
            repo_name = "quinstreet-supervisor-agent-v4"
        
        self.ecr_repository = ecr.Repository(
            self,
            "SupervisorAgentRepository",
            repository_name=repo_name,
            removal_policy=RemovalPolicy.DESTROY,
            empty_on_delete=True,
            image_scan_on_push=True,
            image_tag_mutability=ecr.TagMutability.MUTABLE,
        )

        # S3 bucket for CodeBuild artifacts
        artifacts_bucket = s3.Bucket(
            self,
            "BuildArtifactsBucket",
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,
            encryption=s3.BucketEncryption.S3_MANAGED,
        )
        
        # S3 bucket for agent source code (populated by Runtime stack's CDK Asset)
        # Use stack name to determine bucket name (V2/V4 stacks get suffix)
        bucket_suffix = ""
        if "V2" in construct_id:
            bucket_suffix = "-v2"
        elif "V4" in construct_id:
            bucket_suffix = "-v4"
        
        self.source_bucket = s3.Bucket(
            self,
            "AgentSourceBucket",
            bucket_name=f"quinstreet-agent-source{bucket_suffix}-{self.account}-{self.region}",
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,
            encryption=s3.BucketEncryption.S3_MANAGED,
            versioned=True,  # Track source code versions
        )

        # CodeBuild project for building Docker images (ARM64)
        # Source will be uploaded by Runtime stack deployment
        # S3 BucketDeployment extracts files to bucket root (no zip)
        # Use stack name to determine project name (V2/V4 stacks get suffix)
        build_project_name = "quinstreet-supervisor-agent-build"
        if "V2" in construct_id:
            build_project_name = "quinstreet-supervisor-agent-build-v2"
        elif "V4" in construct_id:
            build_project_name = "quinstreet-supervisor-agent-build-v4"
        
        build_project = codebuild.Project(
            self,
            "SupervisorAgentBuildProject",
            project_name=build_project_name,
            source=codebuild.Source.s3(
                bucket=self.source_bucket,
                path="",  # Use bucket root (files are extracted, not zipped)
            ),
            environment=codebuild.BuildEnvironment(
                build_image=codebuild.LinuxArmBuildImage.AMAZON_LINUX_2_STANDARD_3_0,
                compute_type=codebuild.ComputeType.SMALL,
                privileged=True,  # Required for Docker builds
            ),
            environment_variables={
                "ECR_REPOSITORY_URI": codebuild.BuildEnvironmentVariable(
                    value=self.ecr_repository.repository_uri
                ),
                "AWS_DEFAULT_REGION": codebuild.BuildEnvironmentVariable(
                    value=self.region
                ),
                "IMAGE_TAG": codebuild.BuildEnvironmentVariable(
                    value="latest"
                ),
            },
            build_spec=codebuild.BuildSpec.from_object({
                "version": "0.2",
                "phases": {
                    "pre_build": {
                        "commands": [
                            "echo Logging in to Amazon ECR...",
                            "aws ecr get-login-password --region $AWS_DEFAULT_REGION | docker login --username AWS --password-stdin $ECR_REPOSITORY_URI",
                            "echo Build started on `date`",
                            "COMMIT_HASH=$(echo $CODEBUILD_RESOLVED_SOURCE_VERSION | cut -c 1-7)",
                            "IMAGE_TAG=${COMMIT_HASH:-latest}",
                        ]
                    },
                    "build": {
                        "commands": [
                            "echo Building Supervisor Agent Docker image for ARM64...",
                            "ls -la",  # Debug: show what's in the source directory
                            "# Use SOURCE_HASH if provided (from CDK), otherwise use commit hash",
                            "HASH_TAG=${SOURCE_HASH:-${IMAGE_TAG}}",
                            "echo Using image tag: $HASH_TAG",
                            "docker build --platform linux/arm64 -f agents/supervisor/Dockerfile -t $ECR_REPOSITORY_URI:latest -t $ECR_REPOSITORY_URI:$HASH_TAG .",
                        ]
                    },
                    "post_build": {
                        "commands": [
                            "echo Pushing Docker image...",
                            "HASH_TAG=${SOURCE_HASH:-${IMAGE_TAG}}",
                            "docker push $ECR_REPOSITORY_URI:latest",
                            "docker push $ECR_REPOSITORY_URI:$HASH_TAG",
                            "echo Build completed on `date`",
                            "echo Image tagged as: latest and $HASH_TAG",
                        ]
                    }
                }
            }),
            artifacts=codebuild.Artifacts.s3(
                bucket=artifacts_bucket,
                include_build_id=True,
                package_zip=False,
            ),
            logging=codebuild.LoggingOptions(
                cloud_watch=codebuild.CloudWatchLoggingOptions(
                    log_group=logs.LogGroup(
                        self,
                        "BuildLogGroup",
                        retention=logs.RetentionDays.ONE_WEEK,
                        removal_policy=RemovalPolicy.DESTROY,
                    )
                )
            ),
        )

        # Grant ECR permissions to CodeBuild
        self.ecr_repository.grant_pull_push(build_project)
        
        # Grant S3 read permissions to CodeBuild for source bucket
        self.source_bucket.grant_read(build_project)

        # Outputs
        # Export name with V2/V4 suffix if this is a versioned stack
        export_suffix = ""
        if "V2" in construct_id:
            export_suffix = "V2"
        elif "V4" in construct_id:
            export_suffix = "V4"
        
        CfnOutput(
            self,
            "ECRRepositoryUri",
            value=self.ecr_repository.repository_uri,
            description="ECR Repository URI for Supervisor agent images",
            export_name=f"SupervisorAgentECRUri{export_suffix}",
        )
        
        CfnOutput(
            self,
            "CodeBuildProjectName",
            value=build_project.project_name,
            description="CodeBuild project for building Supervisor agent images",
            export_name=f"SupervisorAgentBuildProject{export_suffix}",
        )
        
        CfnOutput(
            self,
            "SourceBucketName",
            value=self.source_bucket.bucket_name,
            description="S3 bucket for agent source code",
            export_name=f"SupervisorAgentSourceBucket{export_suffix}",
        )

