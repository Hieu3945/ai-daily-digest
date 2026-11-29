"""Sanity checks for the GitHub Actions workflow, so a typo is caught before the 8:00 run."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "daily.yml"


def load_workflow() -> dict:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def triggers(workflow: dict) -> dict:
    # YAML 1.1 reads the key `on:` as the boolean True, so look for both.
    return workflow.get("on") or workflow[True]


def run_step_env(workflow: dict) -> dict[str, str]:
    steps = workflow["jobs"]["digest"]["steps"]
    return next(step["env"] for step in steps if step.get("name") == "Run the pipeline")


def test_runs_daily_at_8am_vietnam_time_and_manually() -> None:
    on = triggers(load_workflow())
    assert on["schedule"] == [{"cron": "0 1 * * *"}]  # 01:00 UTC = 08:00 UTC+7
    assert "workflow_dispatch" in on


def test_passes_every_setting_from_env_example() -> None:
    """Every variable in .env.example must reach the job, otherwise the run fails."""
    example = (ROOT / ".env.example").read_text(encoding="utf-8")
    expected = set(re.findall(r"^([A-Z_]+)=", example, flags=re.MULTILINE))
    assert expected <= set(run_step_env(load_workflow()))


def test_secrets_come_from_github_not_from_the_file() -> None:
    env = run_step_env(load_workflow())
    for name in ["GEMINI_API_KEY", "TELEGRAM_TOKEN", "GOOGLE_CREDENTIALS"]:
        assert env[name] == "${{ secrets." + name + " }}"
