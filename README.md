# AutoWAFR

AutoWAFR turns an AWS workload interview into a draft Well-Architected Review. A solutions architect can check which pillars need another conversation, draft answers with supporting quotes, and give the workload owner a Word report to review.

## Try it with the Customer Portal interview

With Git and Python 3.10 or newer, you can run the coverage check on the included 300-word transcript. It uses the Python standard library and runs entirely on your machine.

```sh
git clone https://github.com/ariesyous/autowafr.git
cd autowafr
python -X utf8 src/war_orchestrator.py transcripts/sample_wafr_discussion.txt --coverage-only
```

If your Python executable is named `python3`, use that in the examples. The sample produces this coverage summary.

```text
Overall coverage: 33%
Pillars with coverage: Security, Performance Efficiency
Pillars needing more info: Operational Excellence, Reliability, Cost Optimization, Sustainability

📋 Recommendation: PARTIAL - Can proceed with covered pillars only
```

**33% means two of the six pillars crossed the keyword threshold.** The team says it tests recovery every quarter, yet Reliability still needs more discussion. A reviewer could follow up with “What recovery time did the last restore test achieve, and how did it compare with your target?” [Read the sample transcript](transcripts/sample_wafr_discussion.txt).

The bundled question bank is labeled `2024` and contains 57 questions. A pillar qualifies when at least 30% of its questions match and it accumulates at least five keyword hits. Below 30% overall coverage gives `INSUFFICIENT`, 30% to below 50% gives `PARTIAL`, and 50% or more gives `PROCEED`. [Question bank](data/waf_question_bank.json) · [AWS pillar definitions](https://docs.aws.amazon.com/wellarchitected/latest/framework/the-pillars-of-the-framework.html)

## See what a review produces

Run the same interview with the mock provider to try the export workflow offline. It produces 16 example answers across the two qualifying pillars. The mock supplies canned findings and quotes for demonstration.

```sh
python -X utf8 src/war_orchestrator.py transcripts/sample_wafr_discussion.txt --workload "Customer Portal (mock demo)" --provider mock
```

![Mock Word report for Customer Portal. Security has 10 medium-risk answers out of 11 and Performance Efficiency has 5 out of 5. Both have zero high-risk answers.](docs/images/customer-portal-mock-report.png)

In this report table, **Coverage** is the share of questions answered within each analyzed pillar. The mock returned an answer for all 16.

| File in `outputs/` | What you can do with it |
| --- | --- |
| `analysis_<timestamp>.json` | Inspect each answer, its proposed evidence, confidence, risks, and gaps. |
| `wat_answers_<timestamp>.txt` | Read the question-by-question answers and copy verified notes into the AWS Well-Architected Tool (WAT). |
| `analysis_<timestamp>_report.docx` | Share an executive summary, risk tables, and pillar findings. Generate it from the JSON with Node.js and npm. |

To generate the Word report, substitute the JSON path printed by your run for the example filename below.

```sh
npm ci
node src/report_generator.js outputs/analysis_YYYYMMDD_HHMMSS.json
```

## Review your own transcripts

Pass one or more UTF-8 `.txt` files, or use `--dir` to read a directory of transcripts. The parser accepts speaker-labeled text and recognizes formats used by Gong and Google Meet. Start with `--coverage-only` to plan the review.

A live run sends one request per question to the selected provider. The transcript text in a request can span the whole conversation. Check proposed evidence against the original conversation before sharing findings.

Install the SDK for your provider and set its credentials in the shell that runs the CLI. If you omit `--provider`, the CLI checks for Anthropic, Bedrock, OpenAI, then Groq credentials and falls back to mock. Docker Compose and the native web app can also read an environment file.

| `--provider` | Default model | Python package | Credentials |
| --- | --- | --- | --- |
| `groq` | `openai/gpt-oss-120b` | `groq` | `GROQ_API_KEY` |
| `anthropic` | `claude-sonnet-5-5` | `anthropic` | `ANTHROPIC_API_KEY` |
| `openai` | `gpt-6-luna` | `openai` | `OPENAI_API_KEY` |
| `bedrock` | `openai.gpt-oss-120b-1:0` | `boto3` | AWS credentials with access to the chosen model and region |

For example, with `GROQ_API_KEY` set, this drafts just the 11 Security answers for the sample.

```sh
python -m pip install groq
python -X utf8 src/war_orchestrator.py transcripts/sample_wafr_discussion.txt --workload "Customer Portal" --provider groq --pillars security
```

The CLI and web app share these defaults. To use another compatible model available to your account, pass `--model` on the CLI or enter its ID in the sidebar’s **Model ID** field. [Anthropic models](https://platform.claude.com/docs/en/models/overview) · [OpenAI model details](https://developers.openai.com/api/docs/models/gpt-6-luna) · [Groq model details](https://console.groq.com/docs/model/openai/gpt-oss-120b) · [Bedrock model details](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-openai-gpt-oss-120b.html)

Use `--region` to select the Bedrock region and `--output-dir` to choose where exports go. Run `python src/war_orchestrator.py --help` for all options.

## Run the web app locally

Docker Compose starts Streamlit, PostgreSQL, and the Word report generator. The app image contains the code, dependencies, and question bank. Compose passes credentials at runtime, and the `./outputs` mount keeps generated reports on the host.

1. Copy `.env.example` to `../autowafr.env`, one directory above the checkout, to keep credentials outside the build. Set `REGISTRATION_CODE` in that file to a private value so you can create the first account. Leave provider keys empty for the mock demo.
2. From the repo root, start the app with `docker compose --env-file ../autowafr.env up --build -d`. Open the [local web app](http://localhost:8501).
3. Choose **Login → Register**, create an account with your code, then sign in. On **Upload**, choose **Mock (Testing)**, upload the sample, and click **Process Transcript**. The option to save the transcript to PostgreSQL is selected by default.
4. On **Analysis**, select the pillars and click **Run Full Analysis**. Open **Results** for downloads and **History** for saved reviews.
5. Stop the app with `docker compose --env-file ../autowafr.env down`. PostgreSQL keeps saved transcripts and reviews in its named volume.

For a native install, initialize an empty PostgreSQL database with `init.sql`, set `DATABASE_URL` and `REGISTRATION_CODE`, then run the commands below. Word downloads also need the Node.js dependencies from `npm ci`. [Database schema](init.sql) · [Environment settings](.env.example)

```sh
python -m pip install -r requirements.txt
python -m streamlit run web/app.py
```

### Writing answers to AWS

The **Results** page can create a WAT workload or update one previously linked in the app. Dedicated `WAT_AWS_*` settings are available. A push writes notes and selected practices to AWS. This release maps questions by position and can guess practice selections for `some` and `most` answers. For an existing review, use the text export to enter choices you have confirmed with the workload owner. [WAT integration](src/wat_client.py)

## Contributing

A change to provider defaults can be checked offline with `python -X utf8 -m unittest discover -s tests` after installing `requirements.txt`. The test runs the sample interview through all four SDKs against a local test server.

A useful parser or coverage issue includes a short synthetic transcript, the speaker or pillar you expected to match, and the output you saw. To change coverage, edit the question bank and run the sample check above. To change the questions sent to a model, start with the analyzer. [Transcript parser](src/transcript_processor.py) · [Question bank](data/waf_question_bank.json) · [Analyzer](src/waf_analyzer.py)

Released under the [MIT License](LICENSE).
