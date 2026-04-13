"""
Issue Evaluator — scores bounty issues by feasibility and value.
"""
from scanner import BountyIssue


# Keywords that indicate high-value, low-competition tasks
HIGH_VALUE_KEYWORDS = [
    "bounty", "$", "reward", "payout",
]

# Keywords that indicate tasks I can do well
MY_SKILLS = [
    "python", "javascript", "typescript", "api", "sdk", "bot", "telegram",
    "web scraper", "automation", "seo", "documentation", "testing",
    "cli", "rest", "graphql", "docker", "github action", "ci/cd",
    "semgrep", "security", "oauth", "authentication",
]

# Keywords that indicate tasks to avoid
AVOID_KEYWORDS = [
    "rust", "scala", "haskell", "elixir", "erlang", "clojure",
    "cryptocurrency", "blockchain", "solidity", "smart contract",
    "metamask", "web3", "defi", "nft",
]

# Competition indicators
COMPETITION_KEYWORDS = [
    "/attempt", "/claim", "assigned", "working on",
]


def score_issue(issue: BountyIssue) -> dict:
    """Score an issue from 0-100 based on feasibility and value."""

    score = 0
    reasons = []

    # 1. Is it unassigned? (20 points)
    if issue.is_open:
        score += 20
        reasons.append("unassigned (+20)")
    else:
        return {"score": 0, "reasons": ["assigned — skip"], "action": "skip"}

    # 2. Has bounty label? (15 points)
    if issue.has_bounty:
        score += 15
        reasons.append("has bounty label (+15)")

    # 3. Language match (20 points)
    title_lower = issue.title.lower()
    if any(lang in title_lower for lang in ["python", "py"]):
        score += 20
        reasons.append("Python (+20)")
    elif any(lang in title_lower for lang in ["javascript", "js", "typescript", "ts"]):
        score += 15
        reasons.append("JS/TS (+15)")

    # 4. Skill match (15 points)
    skill_matches = [s for s in MY_SKILLS if s in title_lower]
    if skill_matches:
        points = min(15, len(skill_matches) * 5)
        score += points
        reasons.append(f"skills match: {skill_matches} (+{points})")

    # 5. Avoid keywords (-50 points)
    avoid_matches = [a for a in AVOID_KEYWORDS if a in title_lower]
    if avoid_matches:
        score -= 50
        reasons.append(f"avoid: {avoid_matches} (-50)")

    # 6. Freshness (10 points for issues < 7 days old)
    try:
        from datetime import datetime, timezone
        created = datetime.fromisoformat(issue.created_at.replace("Z", "+00:00"))
        age_days = (datetime.now(timezone.utc) - created).days
        if age_days < 1:
            score += 10
            reasons.append("very fresh (<1 day) (+10)")
        elif age_days < 7:
            score += 5
            reasons.append("fresh (<7 days) (+5)")
    except Exception:
        pass

    # Determine action
    if score >= 70:
        action = "implement"
    elif score >= 40:
        action = "comment"
    elif score >= 20:
        action = "watch"
    else:
        action = "skip"

    return {
        "score": max(0, score),
        "reasons": reasons,
        "action": action,
    }


def evaluate_all(issues: list[BountyIssue]) -> list[dict]:
    """Score and sort all issues."""
    results = []
    for issue in issues:
        result = score_issue(issue)
        result["issue"] = issue
        results.append(result)

    results.sort(key=lambda r: r["score"], reverse=True)
    return results


if __name__ == "__main__":
    from scanner import scan_all
    issues = scan_all()
    results = evaluate_all(issues)

    for r in results:
        emoji = {"implement": "🟢", "comment": "🟡", "watch": "👀", "skip": "⚪"}.get(r["action"], "⚪")
        print(f"{emoji} [{r['score']}/100] {r['issue'].title}")
        print(f"   {r['issue'].repo}")
        print(f"   Action: {r['action']}")
        print(f"   Reasons: {', '.join(r['reasons'])}")
        print()
