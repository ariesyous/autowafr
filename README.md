# Well-Architected Review Automation

An AI-powered tool that automates AWS Well-Architected Reviews by analyzing meeting transcripts and generating:
- **Coverage Analysis**: Identifies which pillars have sufficient information
- **WAT Answers**: Formatted answers ready to input into the Well-Architected Tool
- **Professional Report**: Detailed .docx report with findings and recommendations

## Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────────┐
│  Transcript(s)  │────▶│  Transcript      │────▶│  Coverage           │
│  (.txt files)   │     │  Processor       │     │  Analyzer           │
└─────────────────┘     └──────────────────┘     └─────────────────────┘
                                                          │
                              ┌────────────────────────────┘
                              ▼
                   ┌──────────────────────┐
                   │  LLM Inference       │
                   │  (Claude/GPT/Bedrock)│
                   └──────────┬───────────┘
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
     ┌─────────────┐  ┌─────────────┐  ┌─────────────┐
     │ WAT Answers │  │ JSON Export │  │ DOCX Report │
     │ (.txt)      │  │ (.json)     │  │ (.docx)     │
     └─────────────┘  └─────────────┘  └─────────────┘
```

## Quick Start

### Prerequisites

```powershell
# Python dependencies
pip install anthropic boto3 openai

# Node.js dependencies (for report generation) - run from project root
npm install docx
```

### Basic Usage

```powershell
# 1. Check coverage of your transcripts
python src/war_orchestrator.py transcript.txt --workload "My App" --coverage-only

# 2. Run full analysis (auto-detects LLM provider from environment variables)
python src/war_orchestrator.py transcript.txt --workload "My App"

# 3. Generate DOCX report from analysis
#    First, find the analysis file:
dir outputs\*.json
#    Then run with the actual filename:
node src/report_generator.js outputs/analysis_20250120_143052.json
#    Or use PowerShell to expand the wildcard:
node src/report_generator.js (Get-ChildItem outputs/analysis_*.json).FullName
```

### CLI Options

| Option | Description |
|--------|-------------|
| `--workload` | Workload name (default: "Workload") |
| `--coverage-only` | Only check coverage, skip LLM analysis |
| `--provider` | LLM provider: `anthropic`, `bedrock`, `openai`, `mock` (auto-detects if not specified) |
| `--model` | Model ID (uses sensible defaults per provider) |
| `--region` | AWS region for Bedrock (default: `us-east-1`) |
| `--output-dir` | Output directory (default: `./outputs`) |
| `--pillars` | Specific pillars to analyze (e.g., `security reliability`) |

### Configuring LLM Providers

The tool auto-detects your LLM provider based on environment variables. Set credentials for the provider you want to use:

#### AWS Bedrock (Default: openai.gpt-oss-120b-1:0)

**Windows (PowerShell):**
```powershell
$env:AWS_ACCESS_KEY_ID = "your-access-key"
$env:AWS_SECRET_ACCESS_KEY = "your-secret-key"
$env:AWS_REGION = "us-east-1"

python src/war_orchestrator.py transcript.txt --workload "My App"
```

**Or use AWS CLI (recommended for persistent credentials):**
```powershell
aws configure
```

**Or explicitly specify provider:**
```powershell
python src/war_orchestrator.py transcript.txt --workload "My App" --provider bedrock
```

#### Anthropic Claude

**Windows (PowerShell):**
```powershell
$env:ANTHROPIC_API_KEY = "your-key"

python src/war_orchestrator.py transcript.txt --workload "My App"
```

#### OpenAI

**Windows (PowerShell):**
```powershell
$env:OPENAI_API_KEY = "your-key"

python src/war_orchestrator.py transcript.txt --workload "My App"
```

#### Linux/macOS (Bash)

```bash
export AWS_ACCESS_KEY_ID="..."
export AWS_SECRET_ACCESS_KEY="..."
export AWS_REGION="us-east-1"
# or
export ANTHROPIC_API_KEY="your-key"
# or
export OPENAI_API_KEY="your-key"

python src/war_orchestrator.py transcript.txt --workload "My App"
```

### Python API Usage

```python
from src.war_orchestrator import WARAutomation
from src.llm_inference import get_bedrock_client, get_anthropic_client

# Initialize
automation = WARAutomation()

# Choose your LLM client
llm_client = get_bedrock_client(region="us-east-1")  # AWS Bedrock
# llm_client = get_anthropic_client()                # Anthropic Claude
# llm_client = get_openai_client()                   # OpenAI

# Process transcripts
transcript = automation.process_transcripts(["meeting1.txt", "meeting2.txt"])

# Check coverage
coverage = automation.check_coverage(transcript)

if coverage.has_sufficient_coverage:
    # Run analysis
    result = automation.run_analysis(
        transcript=transcript,
        coverage=coverage,
        llm_inference_func=llm_client.infer,
        workload_name="My Application"
    )

    # Export outputs
    automation.export_wat_answers(result)
    automation.export_json(result)
```

## Project Structure

```
war-automation/
├── data/
│   └── waf_question_bank.json    # All WAF questions and best practices
├── src/
│   ├── transcript_processor.py   # Parse Gong/Gemini transcripts
│   ├── waf_analyzer.py          # Coverage analysis and prompt generation
│   ├── llm_inference.py         # LLM provider abstraction
│   ├── war_orchestrator.py      # Main orchestrator
│   └── report_generator.js      # DOCX report generation
├── transcripts/                  # Place your transcript files here
├── outputs/                      # Generated outputs
└── README.md
```

## Supported Transcript Formats

- **Gong**: Standard Gong call recording exports
- **Google Meet/Gemini**: Meeting transcripts from Google Meet
- **Generic**: Plain text with speaker attribution (e.g., "Speaker: content")

The processor auto-detects the format and handles:
- Speaker identification
- Timestamp parsing
- Cleaning of filler words and artifacts

## Coverage Analysis

Before running a full analysis, the tool checks if your transcripts contain enough information:

- **PROCEED**: 50%+ pillar coverage - full review recommended
- **PARTIAL**: 30-50% coverage - can proceed with covered pillars
- **INSUFFICIENT**: <30% coverage - need more information

The coverage analyzer uses keyword matching against the WAF question bank to estimate how much of each pillar is discussed in the transcripts.

## Output Files

### WAT Answers (.txt)
Ready-to-use answers for the Well-Architected Tool:
```
Question ID: SEC01
Question: How do you securely operate your workload?

>>> ANSWER: MOST
>>> RISK: LOW
>>> CONFIDENCE: 75%

NOTES (copy to WAT):
Strong security practices with MFA and least privilege. Consider adding automated security testing.

JUSTIFICATION:
Discussion indicated MFA is enforced for all users and IAM policies follow least privilege...
```

### Full Analysis (.json)
Complete structured data for programmatic use or further processing.

### Professional Report (.docx)
Polished Word document including:
- Executive Summary
- Risk Summary Table
- Detailed Pillar Analysis
- Best Practices Met/Gaps
- Recommendations

## Customization

### Adding Custom Keywords

Edit `data/waf_question_bank.json` to add domain-specific keywords:

```json
{
  "id": "SEC01",
  "question": "How do you securely operate your workload?",
  "keywords": ["security", "IAM", "MFA", "your-custom-keyword"]
}
```

### Custom LLM Prompts

Modify `waf_analyzer.py` → `get_analysis_prompt()` to customize how questions are analyzed.

### Report Styling

Modify `report_generator.js` to customize colors, formatting, and sections.

## Limitations

- Transcript quality directly impacts analysis quality
- Questions marked "insufficient_info" need manual follow-up
- Confidence scores are estimates based on keyword coverage
- Should be validated by qualified AWS Solutions Architects

## Future Enhancements

- [ ] MCP server integration for real-time transcript processing
- [ ] Direct AWS WAT API integration
- [ ] Support for Well-Architected Lenses (SaaS, Serverless, etc.)
- [ ] Multi-workload comparison
- [ ] Remediation tracking

## License

Internal use only.
