"""
Bounty Scanner — finds GitHub issues with bounties or help wanted labels.
Uses gh CLI for all GitHub operations.
"""
import json
import subprocess
from dataclasses import dataclass
from datetime import datetime


@dataclass
class BountyIssue:
    repo: str
    title: str
    url: str
    assignees: list
    created_at: str
    labels: list
    body_preview: str

    @property
    def is_open(self) -> bool:
        return len(self.assignees) == 0

    @property
    def has_bounty(self) -> bool:
        bounty_labels = ["bounty", "💰 Bounty", "💎 Bounty", "$"]
        return any(
            bl in str(self.labels).lower() for bl in ["bounty", "$"]
        )

    @property
    def language_hint(self) -> str:
        repo_parts = self.repo.lower()
        if "python" in self.body_preview.lower() or ".py" in self.body_preview:
            return "python"
        if "javascript" in self.body_preview.lower() or ".js" in self.body_preview:
            return "javascript"
        if "typescript" in self.body_preview.lower() or ".ts" in self.body_preview:
            return "typescript"
        return "unknown"


def run_gh(args: list[str]) -> str:
    result = subprocess.run(
        ["gh"] + args,
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode != 0:
        return "[]"
    return result.stdout


def search_bounty_issues(languages: list[str] = None, limit: int = 20) -> list[BountyIssue]:
    if languages is None:
        languages = ["python", "javascript", "typescript"]

    all_issues = []

    for lang in languages:
        raw = run_gh([
            "search", "issues",
            "bounty",
            "--state=open",
            f"--language={lang}",
            "--sort=created",
            "--order=desc",
            f"--limit={limit}",
            "--json", "title,url,repository,assignees,createdAt,labels",
        ])
        try:
            items = json.loads(raw)
        except json.JSONDecodeError:
            continue

        for item in items:
            labels = [l.get("name", "") for l in item.get("labels", [])]
            issue = BountyIssue(
                repo=item["repository"]["nameWithOwner"],
                title=item["title"],
                url=item["url"],
                assignees=[a["login"] for a in item.get("assignees", [])],
                created_at=item.get("createdAt", ""),
                labels=labels,
                body_preview="",
            )
            all_issues.append(issue)

    return all_issues


def search_help_wanted(limit: int = 15) -> list[BountyIssue]:
    raw = run_gh([
        "search", "issues",
        "help wanted",
        "--state=open",
        "--language=python",
        "--sort=created",
        "--order=desc",
        f"--limit={limit}",
        "--json", "title,url,repository,assignees,createdAt,labels",
    ])
    try:
        items = json.loads(raw)
    except json.JSONDecodeError:
        return []

    issues = []
    for item in items:
        labels = [l.get("name", "") for l in item.get("labels", [])]
        issue = BountyIssue(
            repo=item["repository"]["nameWithOwner"],
            title=item["title"],
            url=item["url"],
            assignees=[a["login"] for a in item.get("assignees", [])],
            created_at=item.get("createdAt", ""),
            labels=labels,
            body_preview="",
        )
        issues.append(issue)

    return issues


def scan_all() -> list[BountyIssue]:
    bounty = search_bounty_issues()
    help_wanted = search_help_wanted()

    # Deduplicate by URL
    seen = set()
    unique = []
    for issue in bounty + help_wanted:
        if issue.url not in seen:
            seen.add(issue.url)
            unique.append(issue)

    return unique


if __name__ == "__main__":
    issues = scan_all()
    print(f"Found {len(issues)} issues:")
    for i in issues:
        status = "🟢 OPEN" if i.is_open else "🔴 ASSIGNED"
        bounty = "💰" if i.has_bounty else "  "
        print(f"  {status} {bounty} [{i.repo}] {i.title}")
        print(f"    {i.url}")
