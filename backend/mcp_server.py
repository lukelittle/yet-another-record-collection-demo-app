"""
FastMCP server with tools for querying Luke's record collection.

All analytics (counts, rankings, top-N, distributions) are computed
deterministically in Python. The LLM's job is to turn these results
into fun conversational responses -- not to guess at numbers.
"""

from collections import Counter
from typing import Optional

from fastmcp import FastMCP

from data_loader import Record

# ---------------------------------------------------------------------------
# FastMCP instance
# ---------------------------------------------------------------------------

mcp = FastMCP(
    "Luke's Record Collection",
    instructions="MCP tools for exploring and querying a vinyl record collection exported from Discogs.",
)

# The record collection is injected at startup (see handler.py).
_records: list[Record] = []


def set_records(records: list[Record]):
    """Set the in-memory record collection for tools to query."""
    global _records
    _records = records


def get_records() -> list[Record]:
    return _records


# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _match(value: str, query: str) -> bool:
    """Case-insensitive substring match."""
    return query.lower() in value.lower()


def _decade(year: Optional[int]) -> Optional[str]:
    if year is None:
        return None
    return f"{(year // 10) * 10}s"


def _format_record(r: Record) -> str:
    return r.format_display()


# ---------------------------------------------------------------------------
# MCP Tools
# ---------------------------------------------------------------------------

@mcp.tool()
def get_collection_stats() -> dict:
    """
    Get high-level statistics about the entire record collection.

    Returns total records, unique artists, unique labels, year range,
    format breakdown, decade distribution, and condition summary.
    """
    records = get_records()
    years = [r.year for r in records if r.year]
    conditions = [r.media_condition for r in records if r.media_condition]

    formats = Counter()
    for r in records:
        # Parse format field: "LP, Album, Ltd" -> count "LP"
        fmt = r.format.split(",")[0].strip() if r.format else "Unknown"
        formats[fmt] += 1

    decades = Counter(_decade(r.year) for r in records if r.year)

    return {
        "total_records": len(records),
        "unique_artists": len(set(r.artist.lower() for r in records if r.artist)),
        "unique_labels": len(set(r.label.split(",")[0].strip().lower() for r in records if r.label)),
        "year_range": {
            "earliest": min(years) if years else None,
            "latest": max(years) if years else None,
        },
        "decade_distribution": dict(sorted(decades.items())),
        "format_breakdown": dict(formats.most_common(10)),
        "condition_summary": dict(Counter(conditions).most_common(5)),
        "total_with_year": len(years),
        "total_with_condition": len(conditions),
    }


@mcp.tool()
def get_top_artists(limit: int = 10) -> list[dict]:
    """
    Get the artists that appear most frequently in the collection.

    Args:
        limit: Number of top artists to return (1-50, default 10).

    Returns a ranked list of artists with their record counts.
    """
    limit = max(1, min(50, limit))
    records = get_records()
    counts = Counter(r.artist for r in records if r.artist)
    return [
        {"rank": i + 1, "artist": artist, "count": count}
        for i, (artist, count) in enumerate(counts.most_common(limit))
    ]


@mcp.tool()
def get_top_labels(limit: int = 10) -> list[dict]:
    """
    Get the record labels that appear most frequently in the collection.

    Args:
        limit: Number of top labels to return (1-50, default 10).

    Returns a ranked list of labels with their record counts.
    """
    limit = max(1, min(50, limit))
    records = get_records()
    # Take the first label when multiple are listed
    counts = Counter(
        r.label.split(",")[0].strip()
        for r in records if r.label
    )
    return [
        {"rank": i + 1, "label": label, "count": count}
        for i, (label, count) in enumerate(counts.most_common(limit))
    ]


@mcp.tool()
def get_top_genres(limit: int = 10) -> list[dict]:
    """
    Get the most common genres in the collection.

    Args:
        limit: Number of top genres to return (1-50, default 10).

    Returns a ranked list of genres. Note: genre data depends on the
    Discogs export including a Genre column.
    """
    limit = max(1, min(50, limit))
    records = get_records()
    counts: Counter = Counter()
    for r in records:
        if r.genre:
            for g in r.genre.split(","):
                g = g.strip()
                if g:
                    counts[g] += 1
    if not counts:
        return [{"note": "No genre data available in this export. Try asking about artists, labels, or formats instead."}]
    return [
        {"rank": i + 1, "genre": genre, "count": count}
        for i, (genre, count) in enumerate(counts.most_common(limit))
    ]


@mcp.tool()
def get_top_styles(limit: int = 10) -> list[dict]:
    """
    Get the most common styles/sub-genres in the collection.

    Args:
        limit: Number of top styles to return (1-50, default 10).

    Returns a ranked list of styles. Note: style data depends on the
    Discogs export including a Style column.
    """
    limit = max(1, min(50, limit))
    records = get_records()
    counts: Counter = Counter()
    for r in records:
        if r.style:
            for s in r.style.split(","):
                s = s.strip()
                if s:
                    counts[s] += 1
    if not counts:
        return [{"note": "No style data available in this export. Try asking about artists, labels, or formats instead."}]
    return [
        {"rank": i + 1, "style": style, "count": count}
        for i, (style, count) in enumerate(counts.most_common(limit))
    ]


@mcp.tool()
def get_records_by_artist(artist: str, limit: int = 25) -> list[str]:
    """
    Find all records by a specific artist (case-insensitive substring match).

    Args:
        artist: Artist name to search for.
        limit: Max results (1-100, default 25).

    Returns formatted record strings.
    """
    limit = max(1, min(100, limit))
    records = get_records()
    matches = [r for r in records if _match(r.artist, artist)]
    return [_format_record(r) for r in matches[:limit]] or [
        f"No records found for artist matching '{artist}'."
    ]


@mcp.tool()
def get_records_by_label(label: str, limit: int = 25) -> list[str]:
    """
    Find all records on a specific label (case-insensitive substring match).

    Args:
        label: Label name to search for.
        limit: Max results (1-100, default 25).

    Returns formatted record strings.
    """
    limit = max(1, min(100, limit))
    records = get_records()
    matches = [r for r in records if _match(r.label, label)]
    return [_format_record(r) for r in matches[:limit]] or [
        f"No records found on label matching '{label}'."
    ]


@mcp.tool()
def get_records_by_genre(genre: str, limit: int = 25) -> list[str]:
    """
    Find records matching a genre (case-insensitive substring match).

    Args:
        genre: Genre to search for.
        limit: Max results (1-100, default 25).

    Returns formatted record strings. Note: depends on genre data in the export.
    """
    limit = max(1, min(100, limit))
    records = get_records()
    matches = [r for r in records if _match(r.genre, genre)]
    if not matches:
        return [f"No records found for genre '{genre}'. Note: genre data may not be present in this Discogs export."]
    return [_format_record(r) for r in matches[:limit]]


@mcp.tool()
def search_records(query: str, limit: int = 15) -> list[str]:
    """
    Full-text search across artist, title, label, format, and year.

    Args:
        query: Search term to match against any field.
        limit: Max results (1-50, default 15).

    Returns formatted record strings matching the query.
    """
    limit = max(1, min(50, limit))
    records = get_records()
    q = query.lower()
    matches = []
    for r in records:
        searchable = " ".join([
            r.artist, r.title, r.label, r.format,
            str(r.year or ""), r.genre, r.style,
        ]).lower()
        if q in searchable:
            matches.append(r)
    return [_format_record(r) for r in matches[:limit]] or [
        f"No records found matching '{query}'."
    ]


@mcp.tool()
def get_oldest_records(limit: int = 10) -> list[dict]:
    """
    Get the oldest records in the collection by release year.

    Args:
        limit: Number of records to return (1-50, default 10).

    Returns records sorted by year ascending.
    """
    limit = max(1, min(50, limit))
    records = get_records()
    with_year = [r for r in records if r.year]
    with_year.sort(key=lambda r: r.year)  # type: ignore
    return [
        {"display": _format_record(r), "year": r.year, "artist": r.artist, "title": r.title}
        for r in with_year[:limit]
    ]


@mcp.tool()
def get_newest_records(limit: int = 10) -> list[dict]:
    """
    Get the newest records in the collection by release year.

    Args:
        limit: Number of records to return (1-50, default 10).

    Returns records sorted by year descending.
    """
    limit = max(1, min(50, limit))
    records = get_records()
    with_year = [r for r in records if r.year]
    with_year.sort(key=lambda r: r.year, reverse=True)  # type: ignore
    return [
        {"display": _format_record(r), "year": r.year, "artist": r.artist, "title": r.title}
        for r in with_year[:limit]
    ]


@mcp.tool()
def get_most_expensive_records(limit: int = 10) -> list[dict]:
    """
    Get the most expensive records in the collection by estimated value.

    Args:
        limit: Number of records to return (1-50, default 10).

    Returns records sorted by value descending. Note: estimated value
    depends on the Discogs export including value data.
    """
    limit = max(1, min(50, limit))
    records = get_records()
    with_value = [r for r in records if r.estimated_value is not None]
    if not with_value:
        return [{"note": "No estimated value data available in this Discogs export."}]
    with_value.sort(key=lambda r: r.estimated_value or 0, reverse=True)
    return [
        {
            "display": _format_record(r),
            "estimated_value": r.estimated_value,
            "artist": r.artist,
            "title": r.title,
        }
        for r in with_value[:limit]
    ]


@mcp.tool()
def get_recently_added(limit: int = 10) -> list[dict]:
    """
    Get the most recently added records to the collection.

    Args:
        limit: Number of records to return (1-50, default 10).

    Returns records sorted by date added descending.
    """
    limit = max(1, min(50, limit))
    records = get_records()
    with_date = [r for r in records if r.date_added]
    with_date.sort(key=lambda r: r.date_added, reverse=True)
    return [
        {"display": _format_record(r), "date_added": r.date_added, "artist": r.artist, "title": r.title}
        for r in with_date[:limit]
    ]


@mcp.tool()
def get_decade_breakdown() -> dict:
    """
    Get the distribution of records by decade.

    Returns a mapping of decade -> count and list of records per decade.
    """
    records = get_records()
    decade_records: dict[str, list[str]] = {}
    for r in records:
        d = _decade(r.year)
        if d:
            decade_records.setdefault(d, []).append(_format_record(r))

    return {
        "decades": {
            d: {"count": len(recs), "sample_records": recs[:5]}
            for d, recs in sorted(decade_records.items())
        },
        "total_with_year": sum(len(recs) for recs in decade_records.values()),
    }


@mcp.tool()
def get_format_breakdown() -> dict:
    """
    Get the distribution of record formats (LP, 12", 2xLP, etc.).

    Returns a mapping of format type -> count.
    """
    records = get_records()
    formats = Counter()
    for r in records:
        fmt = r.format.split(",")[0].strip() if r.format else "Unknown"
        formats[fmt] += 1
    return {
        "formats": dict(formats.most_common()),
        "total": len(records),
    }


@mcp.tool()
def get_condition_report() -> dict:
    """
    Get a report on the condition of records in the collection.

    Returns counts by media condition and sleeve condition.
    """
    records = get_records()
    media = Counter(r.media_condition for r in records if r.media_condition)
    sleeve = Counter(r.sleeve_condition for r in records if r.sleeve_condition)
    return {
        "media_condition": dict(media.most_common()),
        "sleeve_condition": dict(sleeve.most_common()),
        "total_with_media_condition": sum(media.values()),
        "total_with_sleeve_condition": sum(sleeve.values()),
        "total_records": len(records),
    }


@mcp.tool()
def compare_decades(decade1: str, decade2: str) -> dict:
    """
    Compare the collection across two decades.

    Args:
        decade1: First decade (e.g., "1980s" or "80s").
        decade2: Second decade (e.g., "2010s" or "10s").

    Returns counts and sample records for each decade.
    """
    def normalize_decade(d: str) -> str:
        d = d.lower().replace("'", "").strip()
        if d.startswith("19") or d.startswith("20"):
            return d[:4] + "s" if not d.endswith("s") else d[:5]
        # Handle "80s" -> "1980s"
        digits = "".join(c for c in d if c.isdigit())
        if digits:
            n = int(digits)
            if n < 100:
                prefix = "19" if n >= 30 else "20"
                return f"{prefix}{n:02d}0s"[:-1] + "0s"
        return d

    d1 = normalize_decade(decade1)
    d2 = normalize_decade(decade2)
    records = get_records()

    def records_for_decade(dec: str) -> list[Record]:
        return [r for r in records if _decade(r.year) == dec]

    recs1 = records_for_decade(d1)
    recs2 = records_for_decade(d2)

    return {
        decade1: {
            "normalized": d1,
            "count": len(recs1),
            "artists": list(set(r.artist for r in recs1))[:10],
            "sample": [_format_record(r) for r in recs1[:5]],
        },
        decade2: {
            "normalized": d2,
            "count": len(recs2),
            "artists": list(set(r.artist for r in recs2))[:10],
            "sample": [_format_record(r) for r in recs2[:5]],
        },
    }


@mcp.tool()
def summarize_collection() -> dict:
    """
    Generate a comprehensive summary of the entire record collection
    suitable for creating a profile of the collector's taste.

    Returns stats, top artists, labels, decades, formats, and notable records.
    """
    records = get_records()
    artist_counts = Counter(r.artist for r in records if r.artist)
    label_counts = Counter(
        r.label.split(",")[0].strip() for r in records if r.label
    )
    decades = Counter(_decade(r.year) for r in records if r.year)
    years = [r.year for r in records if r.year]

    # Recent additions
    with_date = sorted(
        [r for r in records if r.date_added],
        key=lambda r: r.date_added,
        reverse=True,
    )

    return {
        "total_records": len(records),
        "unique_artists": len(set(r.artist.lower() for r in records if r.artist)),
        "year_range": f"{min(years)}\u2013{max(years)}" if years else "unknown",
        "top_artists": [
            {"artist": a, "count": c} for a, c in artist_counts.most_common(8)
        ],
        "top_labels": [
            {"label": l, "count": c} for l, c in label_counts.most_common(8)
        ],
        "decade_distribution": dict(sorted(decades.items())),
        "most_recent_additions": [
            _format_record(r) for r in with_date[:5]
        ],
        "oldest_record": _format_record(min(
            (r for r in records if r.year), key=lambda r: r.year  # type: ignore
        )) if years else None,
        "newest_record": _format_record(max(
            (r for r in records if r.year), key=lambda r: r.year  # type: ignore
        )) if years else None,
    }


@mcp.tool()
def recommend_gift_record() -> dict:
    """
    Analyze the collection to suggest what kind of record Luke would
    appreciate as a gift. Based on artist frequency, labels, decades,
    and formats in the collection.

    Returns a recommendation profile with reasoning.
    """
    records = get_records()
    artist_counts = Counter(r.artist for r in records if r.artist)
    label_counts = Counter(
        r.label.split(",")[0].strip() for r in records if r.label
    )
    decades = Counter(_decade(r.year) for r in records if r.year)
    formats = Counter(
        r.format.split(",")[0].strip() for r in records if r.format
    )

    fav_artists = [a for a, _ in artist_counts.most_common(5)]
    fav_labels = [l for l, _ in label_counts.most_common(5)]
    fav_decades = [d for d, _ in decades.most_common(3)]
    fav_format = formats.most_common(1)[0][0] if formats else "LP"

    return {
        "favorite_artists": fav_artists,
        "favorite_labels": fav_labels,
        "favorite_decades": fav_decades,
        "preferred_format": fav_format,
        "collection_size": len(records),
        "suggestion_notes": (
            f"Luke has {len(records)} records with a strong preference for "
            f"artists like {', '.join(fav_artists[:3])}. "
            f"Favorite labels include {', '.join(fav_labels[:3])}. "
            f"Most records are from the {', '.join(fav_decades[:2])}. "
            f"Preferred format: {fav_format}."
        ),
    }


# ---------------------------------------------------------------------------
# Tool listing (for GET /tools endpoint)
# ---------------------------------------------------------------------------

async def get_tool_definitions() -> list[dict]:
    """Return tool metadata and schemas from FastMCP for the /tools endpoint."""
    tool_objects = await mcp.list_tools()
    tools = []
    for tool in tool_objects:
        tools.append({
            "name": tool.name,
            "description": tool.description,
            "parameters": tool.parameters if hasattr(tool, 'parameters') else {},
        })
    return tools
