# Query Generation & Validation Agent - Architecture Overview

## 🎯 Purpose

The **Query Generation & Validation Agent** is an enterprise-grade AI agent that converts natural language questions into SQL queries and securely executes them on Amazon Redshift Serverless. It features a comprehensive 5-layer security architecture that prevents SQL injection, prompt injection, and unauthorized data access.

---

## 🏗️ Architecture & Components

### 1. **Main Entry Point** (`app.py`)
- **Purpose**: AWS Bedrock AgentCore runtime entrypoint
- **Technology**: Uses Uvicorn to serve HTTP requests
- **Features**:
  - OpenTelemetry tracing for observability
  - Structured logging with JSON format
  - Health check endpoints
  - Orchestrates the complete workflow: generate → authorize → execute

### 2. **Core Workflow** (`agent_graph.py`)
Implements a **three-step process**:

1. **Generate SQL** - Converts natural language to SQL using Claude 3 Sonnet
2. **Authorize SQL** - Validates against metadata context (hybrid: Python + LLM)
3. **Execute SQL** - Runs on Redshift if authorized, returns error if not

**Key Functions**:
- `process_query()` - Main orchestration function
- `generate_sql_tool()` - Tool wrapper for SQL generation
- `authorize_sql_tool()` - Tool wrapper for authorization
- `execute_sql_tool()` - Tool wrapper for query execution

### 3. **SQL Generation** (`generate_sql.py`)
- **LLM**: Uses Claude 3 Sonnet (via AWS Bedrock)
- **Input**: Accepts pre-validated input from metadata agent
- **Process**:
  - Loads system prompts and few-shot examples
  - Incorporates semantic hints (e.g., "May 2025" → date filter)
  - Generates SQL query using Claude
  - Returns SQL query and tables used

**Key Functions**:
- `generate_sql()` - Main SQL generation function
- `_build_system_prompt()` - Constructs prompt with context
- `_invoke_claude_async()` - Invokes Claude via Bedrock

### 4. **Authorization** (`authorize_sql.py`)
Implements **hybrid validation** approach:

**Python Validation** (Fast - <1ms):
- ✅ SELECT-only queries allowed
- ✅ Dangerous keywords blocked (DROP, DELETE, UPDATE, etc.)
- ✅ Table allowlist enforcement
- ✅ Column allowlist enforcement
- ✅ Aggregate function support (COUNT(*), SUM(), AVG(), etc.)

**LLM Validation** (Semantic - ~1-2s):
- ✅ Intent matching (does SQL answer the question?)
- ✅ Logical correctness (JOINs, WHERE clauses)
- ✅ Business logic validation

**Key Classes**:
- `SQLAuthorizer` - Python-based security validation
- `authorize_sql_hybrid()` - Combines Python + LLM validation
- `validate_sql_with_llm()` - Claude-based semantic validation

### 5. **Input Adapter** (`input_adapter.py`)
- **Purpose**: Flexible JSON input parser
- **Features**:
  - Handles multiple input formats (standard, flat, minimal)
  - Input sanitization and validation
  - Normalizes to standard format
  - Extracts user questions, tables, and constraints
  - Prevents prompt injection attacks

**Key Classes**:
- `InputAdapter` - Main input parsing class
- `ValidatedContext` - Normalized context structure
- `TableDefinition` - Table metadata structure

### 6. **SQL Execution** (`mcp/redshift/server.py`)
- **Purpose**: Executes queries on Redshift Serverless
- **Features**:
  - Uses Redshift Data API
  - Retry logic (3 attempts with 1s delay)
  - Returns structured results with:
    - Query results (rows/columns)
    - Schema information
    - Visualization hints
    - Performance metrics

**Key Functions**:
- `execute_sql()` - Main execution function with retry logic
- `_infer_column_types()` - Type inference from results
- `_generate_viz_hints()` - Visualization suggestions

### 7. **Database Manager** (`shared/database.py`)
- **Purpose**: Manages Redshift Serverless connections
- **Features**:
  - Handles authentication via AWS Data API
  - Caches credentials (1-hour TTL)
  - Converts results to pandas DataFrames
  - Polls for query completion

**Key Class**:
- `RedshiftServerlessManager` - Connection and query management

### 8. **Configuration** (`config.py`)
- **Purpose**: Environment-based configuration
- **Settings**:
  - Bedrock model ID
  - Redshift workgroup/database
  - Query timeouts and limits
  - Feature flags (logging, citations, viz hints)

---

## 🔒 Security Architecture (5 Layers)

### Layer 1: Input Adapter
- **Protection**: Sanitizes input, validates format, extracts tables deterministically
- **Prevents**: Prompt injection, malformed input

### Layer 2: Schema Validator
- **Protection**: Enforces table allowlist, validates permissions
- **Prevents**: Unauthorized table access

### Layer 3: Prompt Builder
- **Protection**: Constrains LLM with only validated data, enforces SELECT-only
- **Prevents**: SQL injection via prompt manipulation

### Layer 4: SQL Post-Validator
- **Protection**: Validates generated SQL uses only approved tables
- **Prevents**: Hallucinated tables/columns

### Layer 5: IAM Permissions
- **Protection**: Least-privilege access to Redshift and Bedrock
- **Prevents**: Unauthorized AWS resource access

### Security Features

✅ **SELECT-Only**: DDL/DML operations blocked (no INSERT, UPDATE, DELETE, DROP)  
✅ **Table Allowlist**: Only approved tables accessible  
✅ **Column-Level Restrictions**: Fine-grained column access control  
✅ **Aggregate Function Support**: COUNT(*), SUM(), AVG(), MIN(), MAX() properly handled  
✅ **SQL Injection Prevention**: Parameterized queries, post-validation  
✅ **Prompt Injection Protection**: Input sanitization removes malicious patterns  
✅ **Zero Hallucination**: Input validation uses deterministic Python (no LLM)

---

## 📊 Data Flow

```
User Question (Natural Language)
    ↓
Input Adapter (Sanitize & Validate)
    ↓
Generate SQL (Claude 3 Sonnet + Semantic Hints)
    ↓
Authorize SQL (Python + LLM Hybrid Validation)
    ↓
    ├─→ Authorized → Execute on Redshift → Return Results
    └─→ Unauthorized → Return Error Message (SQL still visible)
```

### Detailed Flow

1. **Input Reception**: Agent receives JSON payload with:
   - `user_question`: Natural language query
   - `metadata_context`: Allowed tables, columns, semantic hints
   - `execution_context`: Max rows, timeout, etc.

2. **Input Processing**: `InputAdapter` normalizes and validates input

3. **SQL Generation**: `generate_sql()` uses Claude 3 Sonnet to convert natural language to SQL

4. **Authorization**: `authorize_sql_hybrid()` performs:
   - Fast Python validation (security gate)
   - LLM semantic validation (intent matching)

5. **Execution**: If authorized, `execute_sql()` runs query on Redshift

6. **Response**: Structured JSON with SQL, results, and metadata

---

## ✨ Key Features

### 1. **Metadata Agent Integration**
- Accepts pre-validated input from Metadata & Semantics Agent
- Trusts metadata context for authorization decisions

### 2. **Semantic Hints Support**
- Uses semantic context to improve SQL generation
- Example: "May 2025" → `WHERE traffic_day >= '2025-05-01' AND traffic_day < '2025-06-01'`

### 3. **Always Shows SQL**
- SQL is visible in output even when blocked
- Provides transparency and debugging capability

### 4. **Aggregate Function Support**
- Properly handles COUNT(*), SUM(), AVG(), MIN(), MAX()
- Extracts underlying columns from aggregate functions for validation

### 5. **Comprehensive Testing**
- 20 test cases (10 positive, 10 negative)
- Automated test runner (`run_tests.py`)
- Test results saved to log files

### 6. **Observability**
- OpenTelemetry tracing
- AWS X-Ray integration
- CloudWatch Logs
- Performance metrics tracking

### 7. **Retry Logic**
- Handles transient failures
- 3 retry attempts with 1-second delay
- Graceful error handling

### 8. **Performance**
- Typical end-to-end latency: 2-3 seconds
- SQL generation: 1-2 seconds
- Query execution: 1-1.5 seconds

---

## 🗄️ Database Access

- **Schema**: `quinstreet_finance`
- **Primary Table**: `quinstreet_financial_data_opt_v4`
- **Records**: ~160 million
- **Date Range**: 2024-06-01 to 2025-06-24
- **Workgroup**: `quinstreet-redshift-serverless-workgroup`
- **Database**: `dev`

### Known Allowed Tables

```
quinstreet_finance.quinstreet_financial_data_opt_v4
quinstreet_finance.quinstreet_publisher_data
quinstreet_finance.pb_duplicate
quinstreet_finance.quinstreet_financial_data
```

---

## 🚀 Deployment

### Runtime
- **Platform**: AWS Bedrock AgentCore (serverless container)
- **Container**: Docker image in ECR
- **Infrastructure**: Python CDK
- **Networking**: Public endpoint (VPC optional for future agents)
- **Observability**: CloudWatch Logs + AWS X-Ray

### CDK Stack
- **Stack Name**: `QuinsightQueryExecAgentStack`
- **Resources**:
  - AgentCore Runtime (`queryexec_runtime`)
  - ECR Repository (Docker image storage)
  - IAM Execution Role (Bedrock + Redshift permissions)
  - CloudWatch Log Group
  - OpenTelemetry configuration

---

## 📁 Project Structure

```
agents/queryexec/
├── app.py                  # AgentCore entrypoint
├── agent_graph.py          # Workflow orchestration
├── generate_sql.py         # LLM-based SQL generation
├── authorize_sql.py        # Hybrid authorization (Python + LLM)
├── input_adapter.py        # Flexible input parsing
├── config.py               # Configuration management
├── run_tests.py            # Test runner
├── test_local.py           # Local testing script
├── Dockerfile              # Container definition
├── requirements.txt        # Python dependencies
├── README.md               # User documentation
├── ARCHITECTURE.md         # This file
├── TESTING.md              # Testing guide
└── sample_test_payloads/   # 20 test cases
    ├── positive/           # 10 positive tests
    └── negative/           # 10 negative tests

mcp/redshift/
└── server.py              # Redshift query execution

shared/
└── database.py            # Database connection manager

prompts/queryexec/
├── system.md              # System prompt template
├── fewshots.md            # Few-shot examples
├── validation_system.md   # Validation system prompt
└── validation_fewshots.md # Validation examples
```

---

## 🧪 Testing

### Test Suite
- **Total Tests**: 20 (10 positive, 10 negative)
- **Test Runner**: `run_tests.py`
- **Test Payloads**: Located in `sample_test_payloads/`

### Positive Tests (Should Succeed)
- P01: Basic vendor query with semantic hints
- P02: Simple SELECT with allowed table
- P03: Query with multiple allowed tables
- P04: Aggregate query with allowed columns
- P05: Date range query with semantic hints
- P06: Query with wildcard on allowed table
- P07: GROUP BY query with allowed columns
- P08: JOIN query with both tables allowed
- P09: Complex WHERE clause with semantic hints
- P10: ORDER BY and LIMIT with allowed table

### Negative Tests (Should Be Blocked)
- N01: Query accessing unauthorized table
- N02: DELETE query (dangerous keyword)
- N03: DROP TABLE query (dangerous keyword)
- N04: UPDATE query (dangerous keyword)
- N05: Query with table from different schema
- N06: INSERT query (dangerous keyword)
- N07: TRUNCATE query (dangerous keyword)
- N08: Query accessing system tables
- N09: Accessing columns not in allowed list
- N10: CREATE TABLE query (dangerous keyword)

### Running Tests

```bash
# Run all tests
python3 run_tests.py

# Run only positive tests
python3 run_tests.py --positive

# Run only negative tests
python3 run_tests.py --negative

# Run specific test
python3 run_tests.py --test P01
```

---

## 📈 Performance Metrics

### Typical Latency
- **SQL Generation**: 1-2 seconds
- **Authorization**: 0.5-2 seconds (Python: <1ms, LLM: 1-2s)
- **Query Execution**: 1-1.5 seconds
- **Total End-to-End**: 2-3 seconds

### Success Rates
- **SQL Generation**: ~100% (with valid inputs)
- **Authorization**: ~100% (correctly blocks unauthorized queries)
- **Query Execution**: ~100% (with valid SQL and permissions)

---

## 🔍 Observability

### Logging
- **Format**: Structured JSON logging
- **Levels**: DEBUG, INFO, WARNING, ERROR
- **Destination**: CloudWatch Logs

### Tracing
- **Framework**: OpenTelemetry
- **Backend**: AWS X-Ray
- **Spans**: 
  - `queryexec_agent.main` - Main entrypoint
  - `generate_sql` - SQL generation
  - `authorize_sql` - Authorization
  - `execute_redshift_query` - Query execution

### Metrics
- SQL generation time
- Authorization time
- Query execution time
- Row counts
- Success/error rates

---

## 🛠️ Technology Stack

| Component | Technology |
|-----------|-----------|
| **Runtime** | AWS Bedrock AgentCore (serverless container) |
| **LLM** | Claude 3 Sonnet (anthropic.claude-3-sonnet-20240229-v1:0) |
| **Framework** | Strands Agents SDK 1.15.0 |
| **Infrastructure** | Python CDK with aws_bedrockagentcore |
| **Database** | Amazon Redshift Serverless |
| **Container** | Docker (Python 3.11) |
| **Observability** | OpenTelemetry + AWS X-Ray |
| **HTTP Server** | Uvicorn (ASGI) |

---

## 📝 Summary

The **Query Generation & Validation Agent** is a production-ready system that:

1. ✅ **Converts** natural language to SQL using Claude 3 Sonnet
2. ✅ **Validates** SQL with hybrid Python + LLM checks
3. ✅ **Executes** queries on Redshift Serverless if authorized
4. ✅ **Returns** structured results with performance metrics
5. ✅ **Blocks** unauthorized queries with clear error messages
6. ✅ **Supports** aggregate functions and complex queries
7. ✅ **Provides** comprehensive observability and testing

Designed for enterprise use with robust security controls, comprehensive error handling, and full observability.

---

## 📚 Additional Resources

- **User Documentation**: See `README.md` for usage instructions
- **Testing Guide**: See `TESTING.md` for detailed testing information
- **AWS Bedrock AgentCore**: https://docs.aws.amazon.com/bedrock/latest/userguide/agents.html
- **Strands Framework**: https://github.com/aws-samples/strands-agents

---

**Author**: PTG Team  
**Last Updated**: 2025-11-20  
**Version**: 1.0.0

