# Two-Agent BA Assistant

Turns raw stakeholder notes into sprint-ready, estimated user stories using the Claude API, with a human product owner approving every story.

## How it works

1. **Requirements agent** reads stakeholder notes and drafts epics, user stories ("As a…, I want…, so that…") and Given/When/Then acceptance criteria. It lists open questions instead of guessing.
2. **Human review**: the product owner approves, edits or rejects each story.
3. **Estimation agent** suggests story points (Fibonacci), a reason, dependencies and risks for each approved story, and flags stories over 8 points to split.
4. **Export**: results are saved to `backlog.csv`, ready to import into Jira or Azure DevOps.

## Tech stack

- Python 3
- Claude API via the `anthropic` Python SDK
- JSON between agents, CSV output
- API key supplied through an environment variable or your organisation's secrets store

## Setup

```bash
python -m venv venv
source venv/bin/activate
pip install anthropic
export ANTHROPIC_API_KEY="your-key-here"   # or load from your secrets store
```

## Run

```bash
python main.py stakeholder_notes.txt backlog.csv
```

Both arguments are optional and default to `stakeholder_notes.txt` and `backlog.csv`.

## Notes

- Don't commit real stakeholder notes or API keys to the repository.
- Most quality gains come from tuning the two system prompts in `main.py`.
