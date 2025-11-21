"""
Pydantic Schema for Query Execution Output

Defines the structured output schema for the Query Execution Agent using Pydantic
models. Ensures type safety and validation of agent responses.
"""
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class PerformanceMetrics(BaseModel):
    """
    Performance metrics for query execution.
    
    Tracks timing information for SQL generation, authorization, and execution.
    """
    sql_generation_ms: float = Field(description="Time taken for SQL generation in milliseconds")
    authorization_ms: float = Field(description="Time taken for authorization in milliseconds")
    query_execution_ms: float = Field(description="Time taken for query execution in milliseconds", default=0.0)
    total_ms: float = Field(description="Total time taken in milliseconds")


class AuditTrail(BaseModel):
    """
    Audit trail information for query execution.
    
    Tracks tables and columns accessed, request ID, and authorization status.
    """
    tables_accessed: List[str] = Field(default_factory=list, description="List of tables accessed")
    columns_accessed: List[str] = Field(default_factory=list, description="List of columns accessed")
    request_id: str = Field(description="Request identifier")
    authorized: bool = Field(description="Whether the query was authorized")
    error: Optional[str] = Field(default=None, description="Error message if any")


class QueryExecutionResult(BaseModel):
    """
    Complete query execution output structure.
    
    Root model for all query execution responses. Contains user question, generated SQL,
    execution status, results, and metadata.
    """
    user_question: str = Field(description="Original natural language question")
    query: Optional[str] = Field(default=None, description="Generated SQL query")
    tables_used: List[str] = Field(default_factory=list, description="List of tables used in the query")
    status: str = Field(description="Execution status: SUCCESS, UNAUTHORIZED, FAILED, or ERROR")
    authorized: bool = Field(description="Whether the query was authorized to execute")
    authorization_message: str = Field(default="", description="Authorization status message")
    rows_returned: int = Field(default=0, description="Number of rows returned")
    columns: List[str] = Field(default_factory=list, description="Column names from query results")
    data: List[Dict[str, Any]] = Field(default_factory=list, description="Query result data rows")
    performance: Optional[PerformanceMetrics] = Field(default=None, description="Performance metrics")
    audit_trail: Optional[AuditTrail] = Field(default=None, description="Audit trail information")
    error: Optional[str] = Field(default=None, description="Error message if execution failed")

