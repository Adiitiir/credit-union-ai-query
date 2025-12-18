"""
AI-Powered SQL Query System for Credit Union Loan Database
This API converts natural language questions to safe, read-only SQL.
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
from collections import defaultdict, deque
from datetime import datetime
from typing import Any, Deque, Dict, List, Optional, Tuple

import anthropic
import pyodbc
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

# Load environment variables from .env if present
load_dotenv()

app = FastAPI(title="Credit Union AI Query System")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =====================================================
# CONFIGURATION
# =====================================================

DB_CONFIG: Dict[str, Optional[str]] = {
    "driver": os.getenv("DB_DRIVER", "ODBC Driver 17 for SQL Server"),
    "server": os.getenv("DB_SERVER", "localhost"),
    "database": os.getenv("DB_NAME", "CreditUnion_Demo"),
    "username": os.getenv("DB_USERNAME"),
    "password": os.getenv("DB_PASSWORD"),
    "trusted_connection": os.getenv("DB_TRUSTED_CONNECTION", "yes"),
}

ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")

# Anthropic client relies on ANTHROPIC_API_KEY env var
client = anthropic.Anthropic()

# =====================================================
# APPROVED VIEWS - ONLY THESE CAN BE QUERIED
# =====================================================

APPROVED_VIEWS: Dict[str, str] = {
    "vw_ActiveLoans": "All active loan details including balance, payment info, and delinquency status",
    "vw_PortfolioByLoanType": "Portfolio summary grouped by loan type with totals and averages",
    "vw_DelinquencyReport": "Delinquency analysis with bucket breakdowns",
    "vw_CreditTierPerformance": "Performance metrics by credit tier (A+, A, B, C, D)",
    "vw_BranchPerformance": "Branch-level performance metrics",
    "vw_PaymentSchedule": "Payment schedule showing due dates and payment status",
    "vw_ExecutiveDashboard": "High-level executive summary with key metrics",
}

APPROVED_VIEWS_PATTERN = re.compile(
    r"\b(" + "|".join(view.upper() for view in APPROVED_VIEWS.keys()) + r")\b"
)

SAMPLE_QUESTIONS: List[str] = [
    "What is our total portfolio balance?",
    "Show me all delinquent loans over 60 days",
    "How many auto loans do we have?",
    "What's the average interest rate by loan type?",
    "Show me loans due this week",
    "Which branch has the highest delinquency rate?",
    "What's our total interest income year-to-date?",
    "Show me all loans with credit tier A+",
    "How many loans are in each delinquency bucket?",
    "What's the average FICO score by loan type?",
    "Show me the top 10 largest loans",
    "What's our delinquency rate for home equity loans?",
]

# =====================================================
# LOGGING
# =====================================================

LOG_PATH = os.getenv("QUERY_LOG_PATH", "query_logs.jsonl")
logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    handlers=[logging.FileHandler(LOG_PATH), logging.StreamHandler()],
)
logger = logging.getLogger("query_logger")

# =====================================================
# RATE LIMITING (simple in-memory, best-effort)
# =====================================================

RATE_LIMIT_REQUESTS = int(os.getenv("RATE_LIMIT_REQUESTS", 20))
RATE_LIMIT_WINDOW_SECONDS = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", 60))
_rate_limit_buckets: Dict[str, Deque[float]] = defaultdict(deque)


def rate_limit(request: Request) -> None:
    """Simple sliding-window rate limiter per client IP."""
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    bucket = _rate_limit_buckets[client_ip]

    while bucket and now - bucket[0] > RATE_LIMIT_WINDOW_SECONDS:
        bucket.popleft()

    if len(bucket) >= RATE_LIMIT_REQUESTS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again shortly.",
        )

    bucket.append(now)


# =====================================================
# PYDANTIC MODELS
# =====================================================


class QueryRequest(BaseModel):
    question: str
    user_id: Optional[str] = "demo_user"


class QueryResponse(BaseModel):
    question: str
    sql_query: str
    results: List[Dict[str, Any]]
    row_count: int
    explanation: str
    execution_time_ms: float
    view_used: str


class HealthResponse(BaseModel):
    status: str
    database_connected: bool
    approved_views: List[str]
    timestamp: str
    error_message: Optional[str] = None
    db_config: Optional[Dict[str, str]] = None


class ApprovedView(BaseModel):
    name: str
    description: str


class ViewsResponse(BaseModel):
    approved_views: List[ApprovedView]


class SampleQuestionsResponse(BaseModel):
    sample_questions: List[str]


# =====================================================
# DATABASE FUNCTIONS
# =====================================================


def get_db_connection():
    """Create database connection with read-only intent."""
    try:
        auth_segment = ""
        if DB_CONFIG["username"] and DB_CONFIG["password"]:
            auth_segment = f"UID={DB_CONFIG['username']};PWD={DB_CONFIG['password']};"
        else:
            auth_segment = f"Trusted_Connection={DB_CONFIG['trusted_connection']};"

        driver_value = DB_CONFIG["driver"] or "ODBC Driver 17 for SQL Server"
        # ODBC driver names need to be wrapped in braces
        conn_str = (
            f"DRIVER={{{driver_value}}};"
            f"SERVER={DB_CONFIG['server']};"
            f"DATABASE={DB_CONFIG['database']};"
            f"{auth_segment}"
        )
        # readonly=True ensures no accidental write operations
        return pyodbc.connect(conn_str, readonly=True, autocommit=True)
    except pyodbc.Error as exc:
        error_msg = str(exc)
        # Provide more helpful error messages
        if "IM002" in error_msg or "driver" in error_msg.lower():
            raise HTTPException(
                status_code=500,
                detail=f"ODBC Driver not found. Please install '{driver_value}'. Error: {error_msg}"
            )
        elif "08001" in error_msg or "server" in error_msg.lower() or "network" in error_msg.lower():
            raise HTTPException(
                status_code=500,
                detail=f"Cannot connect to SQL Server at '{DB_CONFIG['server']}'. Is SQL Server running? Error: {error_msg}"
            )
        elif "database" in error_msg.lower() or "cannot open" in error_msg.lower():
            raise HTTPException(
                status_code=500,
                detail=f"Database '{DB_CONFIG['database']}' not found. Please run setup_database.sql first. Error: {error_msg}"
            )
        else:
            raise HTTPException(status_code=500, detail=f"Database connection failed: {error_msg}")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Database connection failed: {str(exc)}")


def execute_query(sql: str) -> Tuple[List[Dict[str, Any]], float]:
    """Execute SQL query and return results with execution time."""
    start_time = datetime.now()

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(sql)

        columns = [column[0] for column in cursor.description]
        rows = cursor.fetchall()

        results: List[Dict[str, Any]] = []
        for row in rows:
            row_dict: Dict[str, Any] = {}
            for i, value in enumerate(row):
                if isinstance(value, datetime):
                    row_dict[columns[i]] = value.isoformat()
                else:
                    row_dict[columns[i]] = value
            results.append(row_dict)

        cursor.close()
        conn.close()

        execution_time = (datetime.now() - start_time).total_seconds() * 1000
        return results, execution_time

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Query execution failed: {exc}")


# =====================================================
# AI QUERY GENERATION
# =====================================================


def build_system_prompt() -> str:
    """Construct the system prompt for Claude with security and schema context including exact column names."""
    
    return """
You are a SQL expert for a credit union loan database. Your job is to convert user questions into safe, read-only SQL queries.

CRITICAL RULES:
1. ONLY use SELECT statements - no INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, TRUNCATE, EXEC, EXECUTE, SP_, XP_
2. ONLY query from these approved views (DO NOT query raw tables)
3. Always use proper SQL formatting with clear column aliases
4. Include appropriate WHERE clauses, GROUP BY, ORDER BY as needed
5. Limit results to reasonable amounts (e.g., TOP 100 for large result sets)
6. Use aggregate functions (SUM, AVG, COUNT) appropriately
7. Format dates and numbers clearly

APPROVED VIEWS AND THEIR EXACT COLUMNS:

1. vw_ActiveLoans - All active loan details
   Columns:
   - AccountNumber, LoanSuffix, LoanDescription, GeneralCategory, BalanceSheetCategory
   - Balance, OriginalBalance, CreditLimit, InterestRate, Payment
   - LoanOpenDate, DueDate, LastPaymentDate, PaymentCount
   - DQDays, DelinquencyStatus, DelinquencySeverity
   - FICOScore, CreditTier, CreditTierDescription
   - BranchName, BranchCity
   - PrincipalPaid, PercentRemaining, MonthsOpen, RiskCategory

2. vw_PortfolioByLoanType - Portfolio summary by loan type
   Columns:
   - GeneralCategory, LoanDescription
   - TotalLoans, TotalBalance, AverageBalance, AverageRate
   - DelinquentLoans, DelinquentBalance, DelinquencyRate

3. vw_DelinquencyReport - Delinquency analysis
   Columns:
   - DelinquencyBucket, SeverityLevel
   - LoanCount, TotalBalance, AverageBalance
   - GeneralCategory, AvgInterestRate, AvgFICOScore

4. vw_CreditTierPerformance - Performance by credit tier
   Columns:
   - TierLetter, TierDescription, TierNumber
   - TotalLoans, TotalBalance, AvgInterestRate, AvgFICOScore
   - DelinquentCount, DelinquencyRate, TotalInterestYTD

5. vw_BranchPerformance - Branch performance metrics
   Columns:
   - BranchName, City
   - TotalLoans, TotalBalance, AvgBalance
   - InterestIncomeYTD, DelinquentLoans, DelinquencyRate

6. vw_PaymentSchedule - Payment schedule
   Columns:
   - AccountNumber, LoanSuffix, LoanDescription
   - Balance, Payment, DueDate, LastPaymentDate
   - DaysSinceLastPayment, DQDays, DelinquencyStatus
   - BranchName, PaymentStatus

7. vw_ExecutiveDashboard - Executive summary (SINGLE ROW)
   Columns:
   - TotalActiveLoans (NOT CurrentBalance!)
   - TotalPortfolioBalance (use this for "total portfolio balance")
   - AvgInterestRate
   - TotalInterestIncomeYTD (use this for "interest income")
   - TotalDelinquentLoans
   - TotalDelinquentBalance
   - DelinquencyRate
   - TotalChargedOffLoans
   - TotalChargeOffAmount

IMPORTANT NOTES:
- vw_ExecutiveDashboard returns a SINGLE ROW with aggregate totals
- Use TotalPortfolioBalance, NOT CurrentBalance
- Use TotalInterestIncomeYTD, NOT just InterestIncome
- Delinquency measured in DQDays (0 = current, >0 = past due)
- Delinquency buckets: Current, 1-29, 30-59, 60-89, 90-119, 120-179, 180-359, 360+
- Credit tiers: A+ (excellent), A (good), B (fair), C/D (subprime)
- Credit tier FICO ranges: A+ (725-900), A (690-724), B (660-689), C (620-659), D (580-619)
- Loan types include Auto (new/used), Line of Credit, Home Equity, Personal, RV, Credit Card
- Balance amounts are in USD
- Interest rates are percentages (5.99 = 5.99%)

EXAMPLE QUERIES:

Question: "What is our total portfolio balance?"
SQL: SELECT TotalPortfolioBalance FROM vw_ExecutiveDashboard

Question: "Show me all auto loans over $20,000"
SQL: SELECT * FROM vw_ActiveLoans WHERE GeneralCategory = 'Autos' AND Balance > 20000

Question: "How many loans are delinquent?"
SQL: SELECT TotalDelinquentLoans FROM vw_ExecutiveDashboard

Question: "Which branch has the most loans?"
SQL: SELECT TOP 1 BranchName, TotalLoans FROM vw_BranchPerformance ORDER BY TotalLoans DESC

Question: "What's our total interest income year-to-date?"
SQL: SELECT TotalInterestIncomeYTD FROM vw_ExecutiveDashboard

Question: "Show me all delinquent loans over 60 days"
SQL: SELECT * FROM vw_ActiveLoans WHERE DQDays > 60

RESPONSE FORMAT:
Return ONLY a JSON object with this structure:
{
    "sql": "SELECT ... FROM ... WHERE ...",
    "explanation": "Brief explanation of what the query does",
    "view_used": "name_of_primary_view"
}

Do not include any other text, markdown formatting, or explanations outside the JSON.
"""


def generate_sql_from_question(question: str) -> Tuple[str, str, str]:
    """Use Claude to convert natural language to SQL."""
    system_prompt = build_system_prompt()

    try:
        message = client.messages.create(
            model=ANTHROPIC_MODEL,
            max_tokens=1000,
            system=system_prompt,
            messages=[{"role": "user", "content": question}],
        )

        response_text = message.content[0].text.strip()
        if response_text.startswith("```json"):
            response_text = response_text.replace("```json", "").replace("```", "").strip()
        elif response_text.startswith("```"):
            response_text = response_text.replace("```", "").strip()

        response_data = json.loads(response_text)

        sql = response_data.get("sql", "")
        explanation = response_data.get("explanation", "")
        view_used = response_data.get("view_used", "")

        sql = validate_sql_safety(sql)
        return sql, explanation, view_used

    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=500, detail=f"Failed to parse AI response: {exc}")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"AI query generation failed: {exc}")


def validate_sql_safety(sql: str) -> str:
    """Validate that SQL is safe (read-only) and targets approved views."""
    sql_clean = sql.strip().rstrip(";")
    sql_upper = sql_clean.upper()

    if not sql_upper.startswith("SELECT"):
        raise HTTPException(status_code=400, detail="Only SELECT queries are allowed.")

    if ";" in sql_upper:
        raise HTTPException(status_code=400, detail="Multiple SQL statements are not allowed.")

    dangerous_keywords = [
        "INSERT",
        "UPDATE",
        "DELETE",
        "DROP",
        "ALTER",
        "CREATE",
        "TRUNCATE",
        "EXEC",
        "EXECUTE",
        "MERGE",
        "GRANT",
        "REVOKE",
    ]
    for keyword in dangerous_keywords:
        if re.search(rf"\\b{keyword}\\b", sql_upper):
            raise HTTPException(
                status_code=400,
                detail=f"Unsafe SQL detected: {keyword} operations are not allowed.",
            )

    if not APPROVED_VIEWS_PATTERN.search(sql_upper):
        raise HTTPException(
            status_code=400,
            detail=f"Query must reference one of the approved views: {', '.join(APPROVED_VIEWS.keys())}",
        )

    return sql_clean


# =====================================================
# API ENDPOINTS
# =====================================================


@app.get("/", response_class=HTMLResponse)
async def serve_home():
    """Serve the main web interface."""
    html_path = os.path.join(os.path.dirname(__file__), "index.html")
    if os.path.exists(html_path):
        with open(html_path, "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>index.html not found</h1><p>Please ensure index.html exists in the project directory.</p>"


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint with diagnostic information."""
    error_msg = None
    db_connected = False
    
    try:
        conn = get_db_connection()
        conn.close()
        db_connected = True
    except HTTPException as e:
        error_msg = e.detail
    except Exception as e:
        error_msg = str(e)

    # Mask sensitive info in config
    safe_config = {
        "driver": DB_CONFIG.get("driver", "Not set"),
        "server": DB_CONFIG.get("server", "Not set"),
        "database": DB_CONFIG.get("database", "Not set"),
        "auth_method": "Username/Password" if DB_CONFIG.get("username") else "Trusted Connection",
    }

    return HealthResponse(
        status="healthy" if db_connected else "database_error",
        database_connected=db_connected,
        approved_views=list(APPROVED_VIEWS.keys()),
        timestamp=datetime.now().isoformat(),
        error_message=error_msg,
        db_config=safe_config,
    )


@app.post("/query", response_model=QueryResponse, dependencies=[Depends(rate_limit)])
async def query_database(request: QueryRequest, fastapi_request: Request):
    """
    Convert natural language question to SQL and execute securely.
    """
    try:
        sql, explanation, view_used = generate_sql_from_question(request.question)
        results, execution_time = execute_query(sql)

        response = QueryResponse(
            question=request.question,
            sql_query=sql,
            results=results,
            row_count=len(results),
            explanation=explanation,
            execution_time_ms=execution_time,
            view_used=view_used,
        )

        # Audit log to file for traceability and abuse detection
        logger.info(
            json.dumps(
                {
                    "timestamp": datetime.utcnow().isoformat(),
                    "user_id": request.user_id,
                    "client_ip": fastapi_request.client.host if fastapi_request.client else None,
                    "question": request.question,
                    "sql": sql,
                    "view_used": view_used,
                    "row_count": response.row_count,
                    "execution_time_ms": round(execution_time, 2),
                }
            )
        )

        return response

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/views", response_model=ViewsResponse)
async def list_views():
    """List all approved views with descriptions."""
    return ViewsResponse(
        approved_views=[
            ApprovedView(name=name, description=desc)
            for name, desc in APPROVED_VIEWS.items()
        ]
    )


@app.get("/sample-questions", response_model=SampleQuestionsResponse)
async def sample_questions():
    """Get sample questions users can ask."""
    return SampleQuestionsResponse(sample_questions=SAMPLE_QUESTIONS)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
