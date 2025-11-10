# TRAFFIX — The Traffic Insight Agent

An AI-powered storytelling and analytics assistant for transportation analysts, planners, and operations managers in the **District of Columbia and Virginia**.

TRAFFIX helps users understand *why* congestion patterns change by combining structured data (Postgres), unstructured data (Tavily API, OpenAI), and agentic reasoning.

## 🚀 Features

- **Multi-Agent RAG System**: Orchestrated workflow with specialized agents
- **Region-Aware Analysis**: Support for DC and Virginia
- **Three Operating Modes**:
  - Quick Mode: Daily digest with key insights
  - Deep Mode: Comprehensive multi-section reports
  - PDF Reader: Document analysis and Q&A
- **Data Integration**: PostgreSQL (events, weather, trips) + Tavily API
- **Advanced Retrieval**: Multiple strategies (Naive, BM25, Multi-Query, Ensemble)
- **Quality Assurance**: RAGAS evaluation metrics
- **Interactive UI**: Streamlit POC + V0/Vercel production frontend

## 📋 Prerequisites

- Python 3.10+
- PostgreSQL database with traffic data
- Qdrant vector database
- API Keys:
  - OpenAI
  - Tavily
  - Cohere (optional, for reranking)
  - LangSmith (optional, for tracing)

## 🛠️ Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd TRAFFIX_demo_final
```

2. **Create virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure environment**
```bash
cp .env.example .env
# Edit .env with your API keys and database credentials
```

5. **Setup database**
```bash
# Ensure PostgreSQL is running with the required tables:
# - public.events
# - public.weather
# - public.trips
```

6. **Start Qdrant** (if running locally)
```bash
docker run -p 6333:6333 qdrant/qdrant
```

## 🏃 Running the Application

### Streamlit POC
```bash
streamlit run ui/streamlit_app.py
```

### Backend API (if using FastAPI)
```bash
python -m uvicorn api.main:app --reload
```

## 📁 Project Structure

```
traffix/
├── agents/              # Multi-agent system
│   ├── supervisor.py    # Task router and orchestrator
│   ├── research.py      # Data analyst
│   ├── writer.py        # Report generator
│   ├── editor.py        # Quality checker
│   └── evaluator.py     # QA and metrics
├── data/                # Database integration
│   ├── db_connection.py # PostgreSQL connection
│   └── queries.py       # SQL queries
├── retrievers/          # RAG retrieval strategies
│   ├── naive.py
│   ├── bm25.py
│   ├── multi_query.py
│   └── ensemble.py
├── ui/                  # User interfaces
│   ├── streamlit_app.py # Streamlit POC
│   └── frontend_v0/     # V0/Vercel demo
├── evaluation/          # Quality metrics
│   └── ragas_eval.py    # RAGAS evaluation
├── config/              # Configuration
│   └── settings.yaml    # App settings
├── utils/               # Utilities
├── workflows/           # LangGraph workflows
└── tests/               # Test cases
```

## 🎯 Usage Examples

### Quick Mode
```python
from workflows.graph import create_workflow

workflow = create_workflow()
result = workflow.invoke({
    "mode": "quick",
    "region": "Virginia",
    "query": "Why was congestion higher yesterday evening?"
})
```

### Deep Mode
```python
result = workflow.invoke({
    "mode": "deep",
    "region": "District of Columbia",
    "query": "Analyze I-395 congestion patterns for the past week"
})
```

## 📊 Data Schema

### Events Table
- **office_event_id_tag**: Unique event ID
- **system**: Source system (VDOT, WAZE)
- **event_details_level_1/2/3**: Event classification
- **start_time**, **end_time**: Timestamps
- **latitude**, **longitude**: Location
- **state**: Region (DC/VA)

### Weather Table
- **datetime**: Timestamp
- **temp**, **humidity**, **precip**: Weather conditions
- **windspeed**, **visibility**: Environmental factors

### Trips Table
- **date**, **hour**: Temporal keys
- **region**: DC or Virginia
- **total_car_travel_actual/forecast**: Traffic volume
- **network_reliability**, **network_efficiency**: Performance metrics

## 🧪 Testing

```bash
pytest tests/
```

## 📈 Evaluation

Run RAGAS evaluation:
```bash
python evaluation/ragas_eval.py
```

## 🔍 Monitoring

View traces in LangSmith:
```bash
# Ensure LANGCHAIN_TRACING_V2=true in .env
# Visit https://smith.langchain.com
```

## 📝 License

MIT License

## 🤝 Contributing

Contributions welcome! Please read CONTRIBUTING.md for details.

## 📧 Support

For issues and questions, please open a GitHub issue.

