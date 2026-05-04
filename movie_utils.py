"""Helpers for MovieLens-style titles (year in parentheses) and genres."""
import re
from typing import Any, Dict, Optional


_YEAR_RE = re.compile(r"\((\d{4})\)\s*$")


def parse_year_from_title(title: str) -> Optional[int]:
    if title is None:
        return None
    m = _YEAR_RE.search(str(title).strip())
    return int(m.group(1)) if m else None


def split_genres(genres_str) -> list:
    if genres_str is None:
        return []
    try:
        if str(genres_str).lower() == "nan":
            return []
    except Exception:
        pass
    return [g.strip() for g in str(genres_str).split("|") if g.strip()]


def movie_row_to_card(row) -> Dict[str, Any]:
    """Row from movies.csv or merged frame: movieId, title, genres."""
    title = row["title"]
    year = parse_year_from_title(title)
    genres = split_genres(row.get("genres", ""))
    return {
        "movie_id": int(row["movieId"]),
        "title": title,
        "title_short": re.sub(r"\s*\(\d{4}\)\s*$", "", str(title)).strip(),
        "year": year,
        "genres": genres,
        "genres_text": ", ".join(genres) if genres else "Unknown",
    }
