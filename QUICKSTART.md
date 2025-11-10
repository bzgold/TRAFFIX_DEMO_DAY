# TRAFFIX Quick Start Guide

Get TRAFFIX up and running in minutes!

## Prerequisites

1. **Python 3.10+** installed
2. **PostgreSQL database** with traffic data
3. **Qdrant** vector database (local or cloud)
4. **API Keys**:
   - OpenAI API key
   - Tavily API key
   - (Optional) Cohere API key for reranking
   - (Optional) LangSmith API key for tracing

## Step 1: Clone and Install

```bash
# Clone repository
cd TRAFFIX_demo_final

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Step 2: Configure Environment

```bash
# Copy environment template
cp .env.example .env

# Edit .env with your credentials
nano .env
```

Required environment variables:
```
OPENAI_API_KEY=your_openai_api_key
TAVILY_API_KEY=your_tavily_api_key
DB_HOST=localhost
DB_PORT=5432
DB_NAME=traffix
DB_USER=your_db_user
DB_PASSWORD=your_db_password
```

## Step 3: Setup Database

Ensure your PostgreSQL database has these tables:
- `public.events` - Traffic incident events
- `public.weather` - Weather data
- `public.trips` - Hourly trip metrics

## Step 4: Start Qdrant

```bash
# Using Docker (recommended)
docker run -p 6333:6333 qdrant/qdrant

# Or use Qdrant Cloud (update QDRANT_HOST in .env)
```

## Step 5: Run Your First Analysis

### Python API

```python
import asyncio
from workflows.graph import create_workflow

async def main():
    workflow = create_workflow()
    
    result = await workflow.run(
        query="Why was traffic worse on I-395 yesterday?",
        mode="quick",
        region="Virginia"
    )
    
    report = result["final_report"]
    print(report["content"])

asyncio.run(main())
```

### Streamlit UI

```bash
streamlit run ui/streamlit_app.py
```

Visit http://localhost:8501

## Step 6: Try Different Modes

### Quick Mode (Daily Digest)
```python
result = await workflow.run(
    query="What caused delays today?",
    mode="quick",
    region="Virginia"
)
```

### Deep Mode (Comprehensive Analysis)
```python
result = await workflow.run(
    query="Analyze I-395 congestion patterns for the past week",
    mode="deep",
    region="Virginia"
)
```

## Common Use Cases

### 1. Morning Brief
```python
query = "What are today's key traffic issues in DC?"
mode = "quick"
region = "District of Columbia"
```

### 2. Incident Investigation
```python
query = "What caused the major delay on I-66 this morning?"
mode = "deep"
region = "Virginia"
```

### 3. Weekly Report
```python
from datetime import datetime, timedelta

query = "Analyze traffic patterns and trends"
mode = "deep"
time_range = {
    "start": datetime.now() - timedelta(days=7),
    "end": datetime.now()
}
```

### 4. Weather Impact Analysis
```python
query = "How did yesterday's rain affect traffic reliability?"
mode = "deep"
region = "Virginia"
```

## Evaluation

Evaluate report quality with RAGAS:

```python
from evaluation import RAGASEvaluator

evaluator = RAGASEvaluator()
scores = evaluator.evaluate_workflow_result(result)

print(f"Faithfulness: {scores['faithfulness']:.2%}")
print(f"Answer Relevancy: {scores['answer_relevancy']:.2%}")
```

## Architecture Overview

```
User Query → Supervisor → Research Agent → Writer Agent → Editor Agent → Evaluator → Final Report
                              ↓                              
                    [PostgreSQL, Tavily, Vector Store]
```

**Agents:**
- **Supervisor**: Routes queries to appropriate mode
- **Research**: Gathers data from multiple sources
- **Writer**: Creates narrative reports
- **Editor**: Refines quality and accuracy
- **Evaluator**: Assesses quality metrics

## Retrieval Strategies

Choose your retrieval approach:

```python
from retrievers import NaiveRetriever, BM25Retriever, EnsembleRetriever

# Simple semantic search
naive = NaiveRetriever()
results = await naive.retrieve("traffic congestion")

# Keyword matching
bm25 = BM25Retriever()
results = await bm25.retrieve("I-395 delays")

# Best of both worlds
ensemble = EnsembleRetriever()
results = await ensemble.retrieve("rush hour patterns")
```

## Troubleshooting

### Database Connection Issues
```bash
# Test connection
python -c "from data.db_connection import get_db_connection; import asyncio; asyncio.run(get_db_connection().create_pool())"
```

### API Key Issues
```bash
# Verify environment variables
python -c "import os; from dotenv import load_dotenv; load_dotenv(); print('OpenAI:', 'OK' if os.getenv('OPENAI_API_KEY') else 'MISSING')"
```

### Qdrant Connection Issues
```bash
# Check if Qdrant is running
curl http://localhost:6333/
```

## Next Steps

1. **Explore Examples**: Check `examples/example_usage.py`
2. **Run Tests**: `pytest tests/`
3. **Customize Agents**: Edit files in `agents/`
4. **Try Frontend**: `cd ui/frontend_v0 && npm install && npm run dev`
5. **Review Config**: Adjust `config/settings.yaml`

## Getting Help

- **Documentation**: See README.md for full details
- **Examples**: Check `examples/` directory
- **Tests**: Review `tests/` for usage patterns
- **Issues**: Open GitHub issue

## Quick Reference

```bash
# Start Streamlit
streamlit run ui/streamlit_app.py

# Run examples
python examples/example_usage.py

# Run tests
pytest tests/ -v

# Run evaluation
python evaluation/ragas_eval.py

# Start Next.js frontend
cd ui/frontend_v0
npm install
npm run dev
```

Happy analyzing! 🚦

