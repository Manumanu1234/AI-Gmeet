import json
import logging
import re
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

logger = logging.getLogger(__name__)


def _get_json(url: str):
    request = Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "Meetora-Hiring-Profile-Analysis",
    })
    with urlopen(request, timeout=6) as response:
        return json.load(response)


def analyze_github_profile(profile_url: str | None) -> dict | None:
    if not profile_url:
        return None
    parsed = urlsplit(profile_url)
    if (parsed.hostname or "").lower().removeprefix("www.") != "github.com":
        return None
    parts = [part for part in parsed.path.split("/") if part]
    if not parts or not re.fullmatch(r"[A-Za-z0-9-]{1,39}", parts[0]):
        return None

    username = parts[0]
    try:
        profile = _get_json(f"https://api.github.com/users/{username}")
        repositories = _get_json(f"https://api.github.com/users/{username}/repos?sort=pushed&per_page=100")
        if profile.get("type") != "User" or not isinstance(repositories, list):
            return None

        languages: dict[str, int] = {}
        for repository in repositories:
            language = repository.get("language")
            if language:
                languages[language] = languages.get(language, 0) + 1
        top_languages = sorted(languages.items(), key=lambda item: (-item[1], item[0]))[:8]
        stars = sum(int(repository.get("stargazers_count") or 0) for repository in repositories)
        forks = sum(int(repository.get("forks_count") or 0) for repository in repositories)
        recent_repositories = [
            {
                "name": repository.get("name"),
                "description": (repository.get("description") or "")[:240],
                "language": repository.get("language"),
                "stars": int(repository.get("stargazers_count") or 0),
                "pushed_at": repository.get("pushed_at"),
                "url": repository.get("html_url"),
            }
            for repository in repositories[:5]
        ]
        return {
            "username": username,
            "bio": (profile.get("bio") or "")[:500],
            "followers": int(profile.get("followers") or 0),
            "public_repos": int(profile.get("public_repos") or 0),
            "analyzed_repos": len(repositories),
            "stars_in_analyzed_repos": stars,
            "forks_in_analyzed_repos": forks,
            "top_languages": [{"name": name, "repository_count": count} for name, count in top_languages],
            "recent_repositories": recent_repositories,
            "summary": (
                f"{len(repositories)} public repositories analyzed; "
                f"{stars} stars and {forks} forks across them. "
                f"Top languages: {', '.join(name for name, _ in top_languages) or 'not listed'}."
            ),
        }
    except (URLError, TimeoutError, ValueError, TypeError, KeyError):
        logger.exception("Could not analyze GitHub profile %s", username)
        return None