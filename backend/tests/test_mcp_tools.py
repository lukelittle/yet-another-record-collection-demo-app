"""Tests for FastMCP tools — all deterministic, no AWS needed."""

import asyncio
import json
import pytest
from mcp_server import mcp, set_records


def run(coro):
    """Helper to run async tool calls."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


def call_tool(name: str, args: dict = None):
    """Call a FastMCP tool and return parsed result."""
    result = run(mcp.call_tool(name, args or {}))
    # FastMCP v3 returns a ToolResult with .content list
    texts = []
    if hasattr(result, 'content'):
        for item in result.content:
            if hasattr(item, 'text'):
                texts.append(item.text)
            else:
                texts.append(str(item))
    else:
        texts.append(str(result))
    combined = "\n".join(texts)
    try:
        return json.loads(combined)
    except (json.JSONDecodeError, ValueError):
        return combined


class TestGetCollectionStats:
    def test_returns_total(self, loaded_mcp):
        result = call_tool("get_collection_stats")
        assert result["total_records"] == 7

    def test_returns_unique_artists(self, loaded_mcp):
        result = call_tool("get_collection_stats")
        # Grimes(2), Pixies, MGMT, Daft Punk, Kraftwerk, Mingus = 6
        assert result["unique_artists"] == 6

    def test_returns_year_range(self, loaded_mcp):
        result = call_tool("get_collection_stats")
        assert result["year_range"]["earliest"] == 1974
        assert result["year_range"]["latest"] == 2020


class TestGetTopArtists:
    def test_default_limit(self, loaded_mcp):
        result = call_tool("get_top_artists")
        assert isinstance(result, list)
        assert result[0]["artist"] == "Grimes"
        assert result[0]["count"] == 2

    def test_custom_limit(self, loaded_mcp):
        result = call_tool("get_top_artists", {"limit": 3})
        assert len(result) == 3


class TestGetRecordsByArtist:
    def test_finds_artist(self, loaded_mcp):
        result = call_tool("get_records_by_artist", {"artist": "Grimes"})
        assert isinstance(result, list)
        assert len(result) == 2
        assert all("Grimes" in r for r in result)

    def test_case_insensitive(self, loaded_mcp):
        result = call_tool("get_records_by_artist", {"artist": "grimes"})
        assert len(result) == 2

    def test_no_match(self, loaded_mcp):
        result = call_tool("get_records_by_artist", {"artist": "Nonexistent"})
        assert len(result) == 1
        assert "No records found" in result[0]


class TestSearchRecords:
    def test_search_by_title(self, loaded_mcp):
        result = call_tool("search_records", {"query": "Autobahn"})
        assert any("Kraftwerk" in r for r in result)

    def test_search_by_label(self, loaded_mcp):
        result = call_tool("search_records", {"query": "4AD"})
        assert len(result) >= 2

    def test_no_results(self, loaded_mcp):
        result = call_tool("search_records", {"query": "xyznonexistent"})
        assert "No records found" in result[0]


class TestGetOldestRecords:
    def test_oldest(self, loaded_mcp):
        result = call_tool("get_oldest_records", {"limit": 1})
        assert result[0]["year"] == 1974
        assert "Kraftwerk" in result[0]["artist"]


class TestSummarizeCollection:
    def test_summary_structure(self, loaded_mcp):
        result = call_tool("summarize_collection")
        assert "total_records" in result
        assert "top_artists" in result
        assert "top_labels" in result
        assert result["total_records"] == 7


class TestRecommendGiftRecord:
    def test_recommendation(self, loaded_mcp):
        result = call_tool("recommend_gift_record")
        assert "favorite_artists" in result
        assert "suggestion_notes" in result
        assert len(result["favorite_artists"]) > 0
