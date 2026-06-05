# Gemini Context: AutoWAFR

## Project Overview
**AutoWAFR** is an AI-powered tool that automates AWS Well-Architected Reviews (WAR). It processes meeting transcripts to generate coverage analysis, formatted WAT answers, and professional reports. 

It can be used as a:
1.  **CLI Tool**: For direct integration and scripting.
2.  **Web Application**: A Streamlit-based UI with authentication, history, and database storage.

## Tech Stack
-   **Core Logic**: Python (Orchestration, Analysis, LLM Inference)
-   **Web UI**: Streamlit, Pandas
-   **Database**: PostgreSQL, SQLAlchemy, Psycopg2
-   **Reporting**: Node.js (`docx` library)
-   **Containerization**: Docker, Docker Compose
-   **LLMs**: AWS Bedrock, Anthropic Claude, OpenAI, Groq.

## Project Structure
-   `src/`: Core application logic.
    -   `war_orchestrator.py`: CLI entry point & workflow coordinator.
    -   `transcript_processor.py`: Parses transcripts (Gong, Meet, Text).
    -   `waf_analyzer.py`: WAF mapping and coverage logic.
    -   `llm_inference.py`: LLM provider abstraction.
    -   `wat_client.py`: AWS Well-Architected Tool integration.
    -   `report_generator.js`: Node.js script for `.docx` generation.
-   `web/`: Streamlit Web Application.
    -   `app.py`: Main entry point.
    -   `pages/`: UI pages (Login, Upload, Analysis, Results, History).
    -   `components/`: Reusable UI components.
    -   `auth.py`: Authentication logic (Bcrypt).
    -   `database.py` & `models.py`: Database connection and ORM models.
-   `data/`: Configuration and static data.
    -   `waf_question_bank.json`: WAF questions and keywords.
-   `migrations/`: SQL migration files.
-   `transcripts/`: Input directory for meeting transcripts.
-   `outputs/`: Generated results (JSON, Text, DOCX).
-   `autowafr.sh`: Main management script for Docker operations.
-   `docker-compose.yml`: Container orchestration config.

## Key Commands

### Setup (Local)
```bash
pip install -r requirements.txt
npm install
# Ensure PostgreSQL is running and .env is configured
```

### Setup (Docker)
```bash
# Start the full stack (App + DB)
./autowafr.sh start
# OR
docker-compose up -d
```

### Run Web UI
```bash
# Local
streamlit run web/app.py

# Docker (accessible at http://localhost:8501)
./autowafr.sh start
```

### Run Analysis (CLI)
```bash
# Full analysis
python src/war_orchestrator.py transcripts/<file>.txt --workload "My Workload"

# Check coverage only
python src/war_orchestrator.py transcripts/<file>.txt --coverage-only
```

### Management (via autowafr.sh)
```bash
./autowafr.sh logs    # Show logs
./autowafr.sh db      # Open Database shell
./autowafr.sh backup  # Backup database
./autowafr.sh update  # Pull and rebuild
```

### Generate Report (Node.js)
```bash
node src/report_generator.js outputs/analysis_<timestamp>.json
```

## Environment Variables
Create a `.env` file based on `.env.example`.

### Core
-   `DATABASE_URL`: PostgreSQL connection string (e.g., `postgresql://user:pass@localhost:5432/autowafr`).
-   `SECRET_KEY`: For session encryption.
-   `REGISTRATION_CODE`: Optional code to restrict user registration.

### LLM Providers (At least one required)
-   **Groq**: `GROQ_API_KEY`
-   **Anthropic**: `ANTHROPIC_API_KEY`
-   **OpenAI**: `OPENAI_API_KEY`
-   **AWS Bedrock**: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION`

### AWS WAT Integration (Optional)
-   `WAT_AWS_ACCESS_KEY_ID`, `WAT_AWS_SECRET_ACCESS_KEY`, `WAT_AWS_REGION` (if different from Bedrock credentials).