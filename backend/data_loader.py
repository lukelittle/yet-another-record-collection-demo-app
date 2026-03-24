"""
Data ingestion and normalization layer for Discogs CSV exports.

Parses a Discogs CSV export into a normalized internal schema so MCP tools
can query data reliably regardless of export variations.
"""

import csv
import io
import logging
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Normalized record schema
# ---------------------------------------------------------------------------

@dataclass
class Record:
    """A single vinyl record in normalized form."""
    artist: str = ""
    title: str = ""
    label: str = ""
    catalog_number: str = ""
    format: str = ""
    year: Optional[int] = None
    released: str = ""
    release_id: str = ""
    date_added: str = ""
    media_condition: str = ""
    sleeve_condition: str = ""
    rating: str = ""
    folder: str = ""
    notes: str = ""
    # Fields that may or may not be present in every export
    genre: str = ""
    style: str = ""
    country: str = ""
    estimated_value: Optional[float] = None

    def format_display(self) -> str:
        """Human-friendly one-line display."""
        parts = [self.artist, self.title]
        extras = []
        if self.label:
            extras.append(self.label)
        if self.year:
            extras.append(str(self.year))
        if self.format:
            extras.append(self.format)
        line = " \u2013 ".join(p for p in parts if p)
        if extras:
            line += f" ({', '.join(extras)})"
        return line


# ---------------------------------------------------------------------------
# Column mapping
# ---------------------------------------------------------------------------

# Map of normalized field name -> list of possible CSV header variations
COLUMN_MAP: dict[str, list[str]] = {
    "artist": ["artist", "artists", "artist name"],
    "title": ["title", "album", "album title", "release title", "release_title"],
    "label": ["label", "labels", "record label"],
    "catalog_number": ["catalog#", "catalog", "catalog number", "cat#", "catno"],
    "format": ["format", "formats", "media format"],
    "year": ["released", "year", "release year", "release_year"],
    "release_id": ["release_id", "releaseid", "release id", "id"],
    "date_added": ["date added", "date_added", "dateadded", "added"],
    "media_condition": [
        "collection media condition", "media condition",
        "media_condition", "condition",
    ],
    "sleeve_condition": [
        "collection sleeve condition", "sleeve condition",
        "sleeve_condition",
    ],
    "rating": ["rating", "my rating"],
    "folder": ["collectionfolder", "collection folder", "folder"],
    "genre": ["genre", "genres"],
    "style": ["style", "styles"],
    "country": ["country"],
    "notes": ["notes", "comments"],
    "estimated_value": [
        "estimated value", "value", "median", "lowest", "highest",
    ],
}


def _build_header_index(headers: list[str]) -> dict[str, int]:
    """Build a mapping from normalized field name -> CSV column index."""
    lower_headers = [h.strip().lower() for h in headers]
    index: dict[str, int] = {}
    for field_name, variants in COLUMN_MAP.items():
        for variant in variants:
            if variant in lower_headers:
                index[field_name] = lower_headers.index(variant)
                break
    return index


def _safe_int(value: str) -> Optional[int]:
    """Parse a year-like string into an int, or None."""
    value = value.strip()
    if not value:
        return None
    # Handle full dates like "2020-01-15" -> take the year
    if "-" in value and len(value) >= 4:
        value = value[:4]
    try:
        n = int(value)
        # Sanity: only accept years between 1900 and 2099
        if 1900 <= n <= 2099:
            return n
        return None
    except ValueError:
        return None


def _safe_float(value: str) -> Optional[float]:
    """Parse a currency/float string."""
    value = value.strip().replace("$", "").replace(",", "")
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _clean(value: str) -> str:
    return value.strip() if value else ""


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def parse_csv(csv_text: str) -> list[Record]:
    """
    Parse a Discogs CSV export string into a list of normalized Records.

    Handles:
    - variable column names via fuzzy mapping
    - missing columns gracefully
    - messy quoting and encoding
    """
    reader = csv.reader(io.StringIO(csv_text))

    try:
        headers = next(reader)
    except StopIteration:
        logger.warning("CSV is empty")
        return []

    index = _build_header_index(headers)
    logger.info("Mapped CSV columns: %s", {k: headers[v] for k, v in index.items()})

    records: list[Record] = []

    for row_num, row in enumerate(reader, start=2):
        if not any(cell.strip() for cell in row):
            continue  # skip blank rows

        def get(field_name: str) -> str:
            idx = index.get(field_name)
            if idx is None or idx >= len(row):
                return ""
            return row[idx]

        # Clean the artist name: remove Discogs disambiguation like "(4)"
        artist_raw = _clean(get("artist"))
        import re
        artist = re.sub(r"\s*\(\d+\)\s*$", "", artist_raw)

        rec = Record(
            artist=artist,
            title=_clean(get("title")),
            label=_clean(get("label")),
            catalog_number=_clean(get("catalog_number")),
            format=_clean(get("format")),
            year=_safe_int(get("year")),
            released=_clean(get("year")),  # keep raw value too
            release_id=_clean(get("release_id")),
            date_added=_clean(get("date_added")),
            media_condition=_clean(get("media_condition")),
            sleeve_condition=_clean(get("sleeve_condition")),
            rating=_clean(get("rating")),
            folder=_clean(get("folder")),
            genre=_clean(get("genre")),
            style=_clean(get("style")),
            country=_clean(get("country")),
            notes=_clean(get("notes")),
            estimated_value=_safe_float(get("estimated_value")),
        )
        records.append(rec)

    logger.info("Parsed %d records from CSV", len(records))
    return records


# ---------------------------------------------------------------------------
# S3 loader (used in Lambda)
# ---------------------------------------------------------------------------

_cache: dict[str, list[Record]] = {}


def load_from_s3(bucket: str, key: str) -> list[Record]:
    """Download and parse CSV from S3, with simple in-invocation caching."""
    cache_key = f"{bucket}/{key}"
    if cache_key in _cache:
        logger.info("Returning cached records for %s", cache_key)
        return _cache[cache_key]

    import boto3
    s3 = boto3.client("s3")
    logger.info("Downloading s3://%s/%s", bucket, key)
    resp = s3.get_object(Bucket=bucket, Key=key)
    body = resp["Body"].read().decode("utf-8")
    records = parse_csv(body)
    _cache[cache_key] = records
    return records


def load_from_file(path: str) -> list[Record]:
    """Load CSV from a local file path (for local dev / testing)."""
    with open(path, "r", encoding="utf-8") as f:
        return parse_csv(f.read())


def clear_cache():
    """Clear the in-memory cache (useful for testing)."""
    _cache.clear()
