# Gemini Context: AutoWAFR

## Project Overview
**AutoWAFR** is an AI-powered CLI tool that automates AWS Well-Architected Reviews (WAR). It processes meeting transcripts to generate:
1.  **Coverage Analysis**: Determines if transcripts have enough info for a review.
2.  **WAT Answers**: Formatted text ready for the AWS Well-Architected Tool.
3.  **Professional Reports**: A `.docx` document with findings and recommendations.

## Tech Stack
-   **Core Logic**: Python (Orchestration, Analysis, LLM Inference)
-   **Reporting**: Node.js (`docx` library)
-   **LLMs**: Supports AWS Bedrock, Anthropic Claude, OpenAI, and Groq.

## Project Structure
-   `src/war_orchestrator.py`: **Entry point**. CLI that coordinates the workflow.
-   `src/transcript_processor.py`: Parses transcripts (Gong, Google Meet, generic text).
-   `src/waf_analyzer.py`: logic for mapping content to WAF pillars and coverage analysis.
-   `src/llm_inference.py`: Abstraction for LLM providers.
-   `src/report_generator.js`: Node.js script for generating the final DOCX report.
-   `data/waf_question_bank.json`: Contains the WAF questions, keywords, and best practices.
-   `outputs/`: Generated JSON analysis, text answers, and reports.
-   `transcripts/`: Input directory for meeting transcripts.

## Key Commands

### Setup
```bash
pip install anthropic boto3 openai groq
npm install
```

### Run Analysis (Python)
```bash
# Full analysis (auto-detects provider via env vars)
python src/war_orchestrator.py transcripts/<file>.txt --workload "My Workload"

# Check coverage only
python src/war_orchestrator.py transcripts/<file>.txt --coverage-only
```

### Generate Report (Node.js)
```bash
# Generate DOCX from the JSON output of the analysis
node src/report_generator.js outputs/analysis_<timestamp>.json
```

## Environment Variables
Required based on the chosen LLM provider:
-   **AWS Bedrock**: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION`
-   **Anthropic**: `ANTHROPIC_API_KEY`
-   **OpenAI**: `OPENAI_API_KEY`
-   **Groq**: `GROQ_API_KEY`
