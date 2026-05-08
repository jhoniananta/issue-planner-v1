# Issue Planner V1

This is a beginner-friendly AI engineering project built with Python.

The app takes a bug report, feature request, or short product spec and turns it into a structured implementation plan.

V1 is intentionally narrow:

- one input
- one LLM call
- one strict schema
- one JSON output

That is enough to learn the core loop of LLM engineering without getting buried in UI or infrastructure.

## What You Will Learn

- how to call an LLM from Python
- how to force structured output with a schema
- how to separate prompts from application code
- how to validate output before trusting it
- how to add a mock mode for local development

## Project Structure

```text
issue-planner-v1/
|-- issue_planner/
|   |-- api.py
|   |-- __init__.py
|   |-- config.py
|   |-- planner.py
|   |-- prompts.py
|   `-- schema.py
|-- examples/
|   `-- sample_issue.txt
|-- .env.example
|-- .gitignore
|-- main.py
`-- requirements.txt
```

## Step 1: Create and Activate a Virtual Environment

From `C:\Users\yoga\Documents\Programming\AI\issue-planner-v1`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks script execution, run:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\.venv\Scripts\Activate.ps1
```

## Step 2: Install Dependencies

```powershell
pip install -r requirements.txt
```

## Step 3: Add Your API Key

Create a `.env` file from `.env.example` and fill in your key:

```powershell
Copy-Item .env.example .env
```

Then edit `.env`:

```env
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-5.4-mini
```

`gpt-5.4-mini` is the default learning model in this project because it is cheaper and fast enough for structured tasks. OpenAI's current model docs list `gpt-5.5` as the flagship model and `gpt-5.4-mini` as a lower-latency, lower-cost option.

## Step 4: Run the App in Mock Mode

This lets you test the full program flow without making an API call.

```powershell
python main.py --input-file examples\sample_issue.txt --mock
```

## Step 5: Run the App Against the Real API

```powershell
python main.py --input-file examples\sample_issue.txt
```

You can also pass text directly:

```powershell
python main.py --text "Users need a forgot-password flow for the mobile web login page."
```

## Step 6: Save the JSON Output

```powershell
python main.py --input-file examples\sample_issue.txt --save-output output.json
```

## Step 7: Inspect the Prompt and Save a Full Run Artifact

These flags are useful for learning and debugging.

```powershell
python main.py --input-file examples\sample_issue.txt --show-prompt --save-run run.json
```

`--show-prompt`

- prints the exact system and user prompts
- helps you understand why the model answered the way it did

`--save-run`

- saves the full run metadata
- includes the prompts, input text, model name, and structured output
- gives you a lightweight trace you can compare across prompt changes

## Step 8: Run the Evaluation Harness

This is the next important AI-engineering loop after "make one prompt work once".

```powershell
python evaluate.py --mock
```

Run it against the real model:

```powershell
python evaluate.py
```

Save the report and each case run:

```powershell
python evaluate.py --save-report eval-report.json --save-runs-dir eval-runs
```

Fail the command if quality drops under a threshold:

```powershell
python evaluate.py --fail-under 85
```

The dataset lives in `evals/sample_cases.json`.

Each case defines:

- the input issue text
- minimum counts such as tasks or test cases
- required concept groups
- optional forbidden terms

The evaluator is intentionally simple and deterministic. It does not try to be a perfect judge. Its job is to catch obvious regressions when you change prompts or schemas.

## Step 9: Run the FastAPI Server

Start the API server:

```powershell
uvicorn issue_planner.api:app --reload
```

The API will be available at:

- `http://127.0.0.1:8000/health`
- `http://127.0.0.1:8000/plan`
- `http://127.0.0.1:8000/docs`

Example request:

```powershell
Invoke-RestMethod `
  -Uri http://127.0.0.1:8000/plan `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"issue_text":"Add rate limiting to the login endpoint.","use_mock":true}'
```

Example frontend fetch:

```javascript
const response = await fetch("http://127.0.0.1:8000/plan", {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
  },
  body: JSON.stringify({
    issue_text: "Add rate limiting to the login endpoint.",
    use_mock: false,
    include_artifact: false,
  }),
});

const data = await response.json();
console.log(data);
```

For local learning, CORS is open to all origins. Do not keep that configuration for production.

## How the Code Works

`main.py`

- parses CLI arguments
- loads the issue text
- loads environment settings
- runs the planner
- prints JSON

`issue_planner/schema.py`

- defines the output structure with Pydantic
- this is the contract your model output must match

`issue_planner/prompts.py`

- stores the system prompt
- keeps prompt logic out of the CLI file

`issue_planner/planner.py`

- contains the real OpenAI call
- contains a mock mode so you can test without spending tokens
- builds a run artifact so each model call is easier to inspect later

`issue_planner/config.py`

- loads `OPENAI_API_KEY`
- loads the model name from the environment

`evaluate.py`

- loads a dataset of evaluation cases
- runs the planner on each case
- scores output using deterministic checks
- helps you compare prompt changes over time

`issue_planner/api.py`

- exposes the planner as HTTP endpoints
- returns JSON for frontend clients
- adds a health endpoint and OpenAPI docs

## Suggested Exercises After V1

1. Add a `complexity` field to each task.
2. Add a `--format markdown` output mode.
3. Build a FastAPI endpoint instead of a CLI.
4. Store previous runs in SQLite.
5. Add a small eval dataset with 10 example issues.
6. Turn V2 into a RAG app that reads your engineering docs.

## Official References Used

- Structured outputs: [https://platform.openai.com/docs/guides/structured-outputs](https://platform.openai.com/docs/guides/structured-outputs)
- Models: [https://developers.openai.com/api/docs/models](https://developers.openai.com/api/docs/models)
