# Credit Union AI Query System

A production-ready AI-powered natural language to SQL query system that allows non-technical users to query loan data using plain English.

## 🎯 Overview

**Problem**: Users constantly need data from SQL Server but don't know SQL or don't have database access.

**Solution**: AI assistant that converts "show me all delinquent auto loans" → SQL → Results

**Architecture**: User → Web UI → FastAPI → Claude AI → SQL Server Views (Read-Only)

## ✨ Key Features

- 🤖 Natural language to SQL conversion using Claude AI
- 🔒 100% read-only - only SELECT queries on approved views
- 📊 Clean web interface - no SQL knowledge required
- ⚡ Fast query execution with detailed results
- 🎨 Modern, professional UI ready for executive demos
- 🛡️ Multiple layers of security validation
- 📈 Built-in sample questions and view documentation

## 🏗️ Project Structure

```
credit-union-ai-query/
├── setup_database.sql      # Creates database, tables, views, sample data
├── query_api.py           # FastAPI backend with AI integration
├── index.html             # Frontend web interface
├── requirements.txt       # Python dependencies
├── env.example           # Environment variables template (copy to .env)
├── CURSOR_PROMPT.txt     # Complete prompt for Cursor AI
└── README.md             # This file
```

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- SQL Server 2016+ (or SQL Server Express)
- ODBC Driver 17 for SQL Server
- Anthropic API Key ([get one here](https://console.anthropic.com/))

### Step 1: Database Setup

```bash
# Run the setup script in SQL Server Management Studio (SSMS)
# or using sqlcmd:
sqlcmd -S localhost -i setup_database.sql
```

This creates:
- Database: `CreditUnion_Demo`
- Sample loan data (25+ realistic loan records)
- 7 master views for querying
- Reference tables for loan types, branches, credit tiers

### Step 2: Install Python Dependencies

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Step 3: Configure Environment

Create a `.env` file in the project root (or copy `env.example`):

```env
ANTHROPIC_API_KEY=your_api_key_here
DB_SERVER=localhost
DB_NAME=CreditUnion_Demo
DB_DRIVER=ODBC Driver 17 for SQL Server
DB_TRUSTED_CONNECTION=yes
```

### Step 4: Run the Application

```bash
# Start the FastAPI backend
python query_api.py

# Or use uvicorn directly:
uvicorn query_api:app --reload --host 0.0.0.0 --port 8000
```

### Step 5: Open the Web Interface

Open `index.html` in your browser, or navigate to:
```
http://localhost:8000
```

## 📊 Database Schema

### Available Views (Read-Only)

1. **vw_ActiveLoans** - All active loan details
   - Account info, balances, payments, delinquency status
   
2. **vw_PortfolioByLoanType** - Portfolio summary
   - Totals, averages, delinquency rates by loan type
   
3. **vw_DelinquencyReport** - Delinquency analysis
   - Breakdown by DQ buckets (30-59, 60-89, 90+ days)
   
4. **vw_CreditTierPerformance** - Credit tier metrics
   - Performance by FICO score tiers (A+, A, B, C, D)
   
5. **vw_BranchPerformance** - Branch-level metrics
   - Loan counts, balances, delinquency by branch
   
6. **vw_PaymentSchedule** - Payment tracking
   - Due dates, payment status, overdue loans
   
7. **vw_ExecutiveDashboard** - Executive summary
   - High-level KPIs and totals

### Sample Data Included

- Auto loans (new and used)
- Lines of credit
- Home equity loans
- Personal loans
- RV loans
- Mix of credit tiers (excellent to subprime)
- Various delinquency statuses
- Multiple branches

## 💬 Sample Questions

Try asking these questions:

**Portfolio Analysis**
- "What is our total portfolio balance?"
- "How many active loans do we have?"
- "Show me a breakdown by loan type"

**Delinquency**
- "Show me all delinquent loans"
- "What's our total delinquent balance?"
- "Which loans are over 60 days past due?"

**Branch Performance**
- "Which branch has the most loans?"
- "Show me branch performance summary"
- "What's the delinquency rate by branch?"

**Credit Analysis**
- "Show me all loans with credit tier A+"
- "What's the average FICO score for auto loans?"
- "How many loans do we have in each credit tier?"

**Specific Queries**
- "Show me the top 10 largest loans"
- "What loans are due this week?"
- "Show me all auto loans over $20,000"
- "What's our average interest rate by loan type?"

## 🔒 Security Features

### Multi-Layer Protection

1. **SQL Validation**
   - Blocks INSERT, UPDATE, DELETE, DROP, ALTER, CREATE
   - Only allows SELECT statements
   - Validates against approved views only

2. **View-Based Access**
   - Users never query raw tables
   - All access through predefined, tested views
   - Consistent data across all queries

3. **Database Permissions**
   - Use dedicated read-only user
   - SELECT-only permissions
   - No schema modification rights

4. **Query Logging**
   - All queries logged with timestamp
   - User tracking capability
   - Audit trail for compliance

5. **Rate Limiting** (recommended for production)
   - Prevent abuse
   - Fair usage policies

## 🛠️ API Endpoints

### GET /
Health check and system info
```json
{
  "status": "healthy",
  "database_connected": true,
  "approved_views": ["vw_ActiveLoans", ...],
  "timestamp": "2024-12-10T..."
}
```

### POST /query
Main query endpoint
```json
// Request
{
  "question": "Show me all delinquent auto loans",
  "user_id": "optional_user_id"
}

// Response
{
  "question": "Show me all delinquent auto loans",
  "sql_query": "SELECT ... FROM vw_ActiveLoans WHERE ...",
  "results": [...],
  "row_count": 3,
  "explanation": "Retrieves auto loans with DQ days > 0",
  "execution_time_ms": 45.23,
  "view_used": "vw_ActiveLoans"
}
```

### GET /views
List all approved views
```json
{
  "approved_views": [
    {
      "name": "vw_ActiveLoans",
      "description": "All active loan details..."
    },
    ...
  ]
}
```

### GET /sample-questions
Get example questions
```json
{
  "sample_questions": [
    "What is our total portfolio balance?",
    ...
  ]
}
```

## 🎨 Frontend Features

- **Clean Modern UI** - Professional gradient design
- **Auto-complete Sample Questions** - Click to try examples
- **SQL Display** - See generated SQL for learning
- **Results Table** - Clean, sortable data display
- **Query Stats** - Execution time, row count, view used
- **Error Handling** - Friendly error messages
- **Loading States** - Visual feedback during queries
- **Responsive Design** - Works on mobile and desktop

## 📝 Configuration Options

### Database Connection

Edit in `query_api.py`:
```python
DB_CONFIG = {
    "driver": "{ODBC Driver 17 for SQL Server}",
    "server": "your_server",
    "database": "CreditUnion_Demo",
    "username": "readonly_user",  # Optional
    "password": "password",       # Optional
    "trusted_connection": "yes"   # For Windows Auth
}
```

### Claude AI Model

Change in `query_api.py`:
```python
client.messages.create(
    model="claude-sonnet-4-20250514",  # Current model
    # Or use: "claude-3-5-sonnet-20241022" for cheaper queries
    max_tokens=1000,
    ...
)
```

## 🧪 Testing

### Test SQL Safety
```python
# These should be BLOCKED:
"DROP TABLE loans_main"
"UPDATE loans SET balance = 0"
"INSERT INTO loans VALUES (...)"
"DELETE FROM loans"

# These should WORK:
"SELECT * FROM vw_ActiveLoans WHERE Balance > 10000"
"SELECT COUNT(*) FROM vw_DelinquencyReport"
```

### Test Natural Language Variety
- Different phrasings: "show me", "get all", "find", "list"
- Complex filters: "over $20k and past due"
- Aggregations: "total", "average", "count"
- Time references: "this week", "last month", "year to date"

## 🚀 Production Deployment

### Recommended Setup

1. **Use a dedicated read-only SQL user**
   ```sql
   CREATE LOGIN readonly_app WITH PASSWORD = 'SecurePassword123!';
   CREATE USER readonly_app FOR LOGIN readonly_app;
   GRANT SELECT ON SCHEMA::dbo TO readonly_app;
   ```

2. **Add authentication to the API**
   - JWT tokens
   - API keys per user/department
   - Integration with company SSO

3. **Enable HTTPS**
   - Use nginx or similar as reverse proxy
   - SSL certificates (Let's Encrypt)

4. **Add rate limiting**
   ```python
   from slowapi import Limiter
   limiter = Limiter(key_func=get_remote_address)
   
   @app.post("/query")
   @limiter.limit("10/minute")
   async def query_database(...):
       ...
   ```

5. **Set up monitoring**
   - Query response times
   - Error rates
   - Most common questions
   - View usage statistics

6. **Add query caching** (optional)
   - Cache common queries
   - Reduce database load
   - Faster response times

## 📈 Future Enhancements

- [ ] Export results to Excel/CSV
- [ ] Save favorite queries
- [ ] Query history per user
- [ ] Data visualization (charts/graphs)
- [ ] Scheduled reports via email
- [ ] Multi-database support
- [ ] Query result caching
- [ ] Natural language improvements based on usage
- [ ] Integration with Slack/Teams
- [ ] Mobile app

## 🤝 Contributing

This is a demo/proof-of-concept. For production use:

1. Review and test all security measures
2. Customize views for your specific database schema
3. Add proper authentication and authorization
4. Implement comprehensive logging and monitoring
5. Test thoroughly with real users

## 📄 License

Internal use only - Credit Union demo project

## 🆘 Troubleshooting

### "Database connection failed"
- Check SQL Server is running
- Verify connection string in `.env`
- Ensure ODBC driver is installed
- Check firewall settings

### "Module 'pyodbc' not found"
```bash
pip install pyodbc
# On Linux, you may need:
sudo apt-get install unixodbc-dev
```

### "Anthropic API error"
- Verify API key in `.env`
- Check you have API credits
- Ensure internet connection

### "Query rejected - unsafe SQL"
- This is working correctly!
- System blocked potentially dangerous SQL
- Try rephrasing your question

## 📞 Support

For questions about this demo:
- Review the code comments
- Check the CURSOR_PROMPT.txt file
- Test with sample questions first

## 🎓 Learn More

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Anthropic Claude API](https://docs.anthropic.com/)
- [SQL Server Views](https://docs.microsoft.com/en-us/sql/t-sql/statements/create-view-transact-sql)

---

**Built with ❤️ for making data accessible to everyone**
