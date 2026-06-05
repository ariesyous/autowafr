# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**autowafr** is an AI-powered tool that automates AWS Well-Architected Reviews by analyzing meeting transcripts and generating coverage analysis, WAT-formatted answers, and professional DOCX reports.

## Commands

### Setup
```powershell
# Python dependencies
pip install anthropic boto3 openai groq streamlit pandas

# Node.js dependencies (for report generation) - run from project root
npm install docx
```

### Running the Tool

#### Web UI (Recommended)
```powershell
# Start the Streamlit web interface
streamlit run web/app.py
```
The web UI provides:
- Multi-file transcript upload with preview
- Interactive coverage analysis with charts
- Real-time progress during analysis
- Download buttons for JSON, WAT text, and DOCX reports

#### Command Line
```powershell
# Coverage analysis only (no LLM calls)
python src/war_orchestrator.py transcript.txt --workload "My App" --coverage-only

# Full analysis (auto-detects provider from environment variables)
python src/war_orchestrator.py transcript.txt --workload "My App"

# Explicit provider selection
python src/war_orchestrator.py transcript.txt --workload "My App" --provider bedrock --region us-east-1

# Generate DOCX report from analysis JSON (use actual filename or PowerShell expansion)
node src/report_generator.js outputs/analysis_20250120_143052.json
node src/report_generator.js (Get-ChildItem outputs/analysis_*.json).FullName
```

### CLI Options
- `--provider` - LLM provider: `anthropic`, `bedrock`, `openai`, `groq`, `mock` (auto-detects if not set)
- `--model` - Model ID (defaults: Bedrock `openai.gpt-oss-120b-1:0`, Groq `openai/gpt-oss-120b`)
- `--region` - AWS region for Bedrock (default: `us-east-1`)
- `--coverage-only` - Only check coverage, skip LLM analysis
- `--pillars` - Specific pillars to analyze (e.g., `security reliability`)

### Environment Variables (Windows PowerShell)
```powershell
# AWS Bedrock
$env:AWS_ACCESS_KEY_ID = "..."
$env:AWS_SECRET_ACCESS_KEY = "..."
$env:AWS_REGION = "us-east-1"

# Or Anthropic
$env:ANTHROPIC_API_KEY = "..."

# Or OpenAI
$env:OPENAI_API_KEY = "..."

# Or Groq
$env:GROQ_API_KEY = "..."
```

## Architecture

```
Transcripts → TranscriptProcessor → WAFAnalyzer → LLMInference → Outputs (WAT .txt, JSON, DOCX)
```

### Core Modules

| File | Purpose |
|------|---------|
| `src/war_orchestrator.py` | Main entry point and CLI. Coordinates all components via `WARAutomation` class |
| `src/transcript_processor.py` | Parses transcripts (Gong, Google Meet, generic). Auto-detects format |
| `src/waf_analyzer.py` | Coverage analysis and LLM prompt generation. Maps transcript content to WAF pillars |
| `src/llm_inference.py` | LLM abstraction layer. Implementations: `AnthropicClient`, `BedrockClient`, `OpenAIClient`, `GroqClient`, `MockClient` |
| `src/report_generator.js` | Generates professional DOCX reports using `docx` library |
| `data/waf_question_bank.json` | WAF question bank with 5 pillars (OPS, SEC, REL, PER, COST), keywords, and best practices |

### Web UI Modules

| File | Purpose |
|------|---------|
| `web/app.py` | Main Streamlit entry point with session state management |
| `web/pages/1_Upload.py` | File upload, transcript preview, and provider configuration |
| `web/pages/2_Analysis.py` | Coverage analysis display and full analysis with progress tracking |
| `web/pages/3_Results.py` | Results view with risk summary, pillar details, and report downloads |
| `web/components/sidebar.py` | Provider settings sidebar component |
| `web/components/progress.py` | Progress tracking helpers for analysis |

### Key Classes and Enums

**waf_analyzer.py:**
- `AnswerValue` enum: `none`, `some`, `most`, `all`, `insufficient_info`, `not_applicable`
- `RiskLevel` enum: `high`, `medium`, `low`
- `CoverageReport`: Contains pillar coverage scores and recommendation (PROCEED/PARTIAL/INSUFFICIENT)

**llm_inference.py:**
- `BaseLLMClient`: Abstract base for LLM providers
- `create_llm_client()`: Factory function that auto-selects provider based on available API keys

## Extending the Tool

### Adding Custom Keywords
Edit `data/waf_question_bank.json` to add domain-specific keywords for better coverage matching.

### Custom LLM Prompts
Modify `waf_analyzer.py` → `get_analysis_prompt()` to customize question analysis.

### Adding New LLM Providers
Extend `BaseLLMClient` in `llm_inference.py` and add to the factory function.

### Report Customization
Modify `report_generator.js` to change colors, formatting, and sections.

## Coverage Thresholds

- **PROCEED** (≥50%): Full review recommended
- **PARTIAL** (30-50%): Can proceed with covered pillars only
- **INSUFFICIENT** (<30%): Need more transcript information
