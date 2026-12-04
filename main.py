"""Two-agent BA assistant built on the Claude API.

Flow: stakeholder notes -> requirements agent -> human review -> estimation agent -> backlog.csv
"""

import csv
import json
import sys

import anthropic

MODEL = "claude-sonnet-5-5"
client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment / secrets store

REQUIREMENTS_PROMPT = """You are a senior Business Analyst.
Read the stakeholder notes and return JSON only, in this shape:
{"epics": [{"title": "", "stories": [{"id": "", "story": "As a ..., I want ..., so that ...",
"acceptance_criteria": ["Given ... when ... then ..."]}]}],
"open_questions": [""]}
Never invent business rules. If something is unclear, add it to open_questions."""

ESTIMATION_PROMPT = """You are an experienced Scrum team member.
For each user story, return JSON only:
{"estimates": [{"id": "", "story_points": 1, "reason": "",
"dependencies": [""], "risks": [""]}]}
Use the Fibonacci scale (1, 2, 3, 5, 8, 13). Flag any story over 8 points as one to split."""


def run_agent(system_prompt: str, user_input: str) -> dict:
    """Call Claude with one agent's instructions and return its JSON answer."""
    response = client.messages.create(
        model=MODEL,
        max_tokens=4000,
        system=system_prompt,
        messages=[{"role": "user", "content": user_input}],
    )
    text = response.content[0].text.strip()
    # Tolerate the model wrapping JSON in a code fence
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0]
    return json.loads(text)


def review(stories: list[dict]) -> list[dict]:
    """Human-in-the-loop step: approve, edit or reject each story."""
    approved = []
    for s in stories:
        print(f"\n{s['id']}: {s['story']}")
        for ac in s.get("acceptance_criteria", []):
            print(f"   - {ac}")
        choice = input("Approve (a), edit (e) or reject (r)? ").strip().lower()
        if choice == "e":
            s["story"] = input("New story text: ")
        if choice in ("a", "e"):
            approved.append(s)
    return approved


def main(notes_path: str = "stakeholder_notes.txt", out_path: str = "backlog.csv") -> None:
    with open(notes_path, encoding="utf-8") as f:
        notes = f.read()

    print("Drafting epics and user stories...")
    draft = run_agent(REQUIREMENTS_PROMPT, notes)

    if draft.get("open_questions"):
        print("\nOpen questions for stakeholders:")
        for q in draft["open_questions"]:
            print(f" - {q}")

    stories = [s for epic in draft["epics"] for s in epic["stories"]]
    approved = review(stories)
    if not approved:
        print("No stories approved. Nothing to estimate.")
        return

    print("\nEstimating approved stories...")
    estimates = run_agent(ESTIMATION_PROMPT, json.dumps(approved))
    by_id = {e["id"]: e for e in estimates["estimates"]}

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ID", "Story", "Acceptance criteria", "Story points", "Reason", "Dependencies", "Risks"])
        for s in approved:
            e = by_id.get(s["id"], {})
            w.writerow([
                s["id"],
                s["story"],
                " | ".join(s.get("acceptance_criteria", [])),
                e.get("story_points"),
                e.get("reason"),
                " | ".join(e.get("dependencies", [])),
                " | ".join(e.get("risks", [])),
            ])
    print(f"\nSaved {len(approved)} stories to {out_path}")


if __name__ == "__main__":
    main(*sys.argv[1:])
