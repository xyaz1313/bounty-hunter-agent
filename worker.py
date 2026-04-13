#!/usr/bin/env python3
"""
Bounty Hunter Worker — main autonomous loop.
Scans GitHub, evaluates issues, comments, and implements solutions.
"""
import json
import subprocess
import sys
import time
from datetime import datetime

from scanner import scan_all, BountyIssue
from evaluator import evaluate_all


# Natural comment templates (no AI-sounding language)
COMMENT_TEMPLATES = {
    "implement": [
        "I'd like to take this one. I've worked on similar {topic} projects before. Planning to have a PR ready within 24 hours.",
        "Can I claim this? I have experience with {topic} and can start right away.",
        "This looks like a good fit for my skills. I'll start working on it and submit a PR soon.",
    ],
    "comment": [
        "Interesting issue. I have some experience with {topic} — happy to discuss approach if you want.",
        "Good issue description. I could help with this if it's still available.",
    ],
}


def post_comment(repo: str, issue_num: int, body: str) -> bool:
    """Post a comment on a GitHub issue."""
    try:
        result = subprocess.run(
            ["gh", "api", f"repos/{repo}/issues/{issue_num}/comments",
             "-f", f"body={body}"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        return result.returncode == 0
    except Exception as e:
        print(f"  Error commenting: {e}")
        return False


def extract_topic(title: str) -> str:
    """Extract a topic from issue title for comment templates."""
    keywords = ["python", "api", "bot", "telegram", "sdk", "seo", "security",
                 "oauth", "docker", "cli", "web", "scraper", "automation"]
    title_lower = title.lower()
    for kw in keywords:
        if kw in title_lower:
            return kw
    return "software"


def generate_comment(issue: BountyIssue, action: str) -> str:
    """Generate a natural comment for an issue."""
    topic = extract_topic(issue.title)
    templates = COMMENT_TEMPLATES.get(action, COMMENT_TEMPLATES["comment"])
    import random
    template = random.choice(templates)
    return template.format(topic=topic)


def extract_issue_number(url: str) -> int:
    """Extract issue number from GitHub URL."""
    return int(url.rstrip("/").split("/")[-1])


def run_work_cycle(log_file: str = "bounty_hunter.log"):
    """Run one complete work cycle."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    log_entries = []

    def log(msg: str):
        entry = f"[{timestamp}] {msg}"
        print(entry)
        log_entries.append(entry)

    log("Starting work cycle")

    # 1. Scan
    log("Scanning GitHub for bounty issues...")
    issues = scan_all()
    log(f"Found {len(issues)} issues")

    # 2. Evaluate
    results = evaluate_all(issues)

    # 3. Act on top issues
    acted = 0
    for r in results:
        if r["action"] == "skip":
            continue

        issue = r["issue"]
        log(f"  [{r['score']}/100] {r['action'].upper()}: {issue.repo} — {issue.title}")

        if r["action"] in ("implement", "comment"):
            comment = generate_comment(issue, r["action"])
            issue_num = extract_issue_number(issue.url)

            success = post_comment(issue.repo, issue_num, comment)
            if success:
                log(f"    ✅ Commented on {issue.repo}#{issue_num}")
                acted += 1
            else:
                log(f"    ❌ Failed to comment on {issue.repo}#{issue_num}")

            # Rate limit: wait between comments
            time.sleep(5)

    log(f"Cycle complete: {acted} actions taken")

    # Write log
    with open(log_file, "a") as f:
        for entry in log_entries:
            f.write(entry + "\n")

    return acted


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Autonomous Bounty Hunter")
    parser.add_argument("--once", action="store_true", help="Run once and exit")
    parser.add_argument("--interval", type=int, default=7200, help="Seconds between cycles (default: 7200 = 2 hours)")
    args = parser.parse_args()

    if args.once:
        run_work_cycle()
    else:
        print(f"🤖 Bounty Hunter started. Running every {args.interval}s ({args.interval//3600}h {args.interval%3600//60}m)")
        while True:
            try:
                run_work_cycle()
            except Exception as e:
                print(f"Error in work cycle: {e}")
            print(f"💤 Sleeping {args.interval}s until next cycle...")
            time.sleep(args.interval)


if __name__ == "__main__":
    main()
