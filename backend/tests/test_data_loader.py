"""Tests for the CSV data ingestion and normalization layer."""

import pytest
from data_loader import parse_csv, Record


class TestParseCSV:
    def test_parses_correct_number_of_records(self, sample_csv):
        records = parse_csv(sample_csv)
        assert len(records) == 7

    def test_artist_name_cleaned(self, sample_csv):
        records = parse_csv(sample_csv)
        grimes = [r for r in records if "grimes" in r.artist.lower()]
        assert len(grimes) == 2
        # Should strip "(4)" disambiguation
        assert all(r.artist == "Grimes" for r in grimes)

    def test_year_parsed(self, sample_csv):
        records = parse_csv(sample_csv)
        kraftwerk = [r for r in records if r.artist == "Kraftwerk"][0]
        assert kraftwerk.year == 1974

    def test_label_parsed(self, sample_csv):
        records = parse_csv(sample_csv)
        pixies = [r for r in records if r.artist == "Pixies"][0]
        assert pixies.label == "4AD"

    def test_format_parsed(self, sample_csv):
        records = parse_csv(sample_csv)
        daft = [r for r in records if r.artist == "Daft Punk"][0]
        assert "2xLP" in daft.format

    def test_condition_parsed(self, sample_csv):
        records = parse_csv(sample_csv)
        grimes = [r for r in records if r.title == "Visions"][0]
        assert grimes.media_condition == "Mint (M)"
        assert grimes.sleeve_condition == "Mint (M)"

    def test_missing_condition_is_empty(self, sample_csv):
        records = parse_csv(sample_csv)
        pixies = [r for r in records if r.artist == "Pixies"][0]
        assert pixies.media_condition == ""

    def test_date_added_parsed(self, sample_csv):
        records = parse_csv(sample_csv)
        mgmt = [r for r in records if r.artist == "MGMT"][0]
        assert "2019" in mgmt.date_added

    def test_empty_csv(self):
        assert parse_csv("") == []

    def test_headers_only(self):
        assert parse_csv("Artist,Title,Label\n") == []

    def test_format_display(self, sample_csv):
        records = parse_csv(sample_csv)
        display = records[0].format_display()
        assert "Grimes" in display
        assert "Visions" in display


class TestYearParsing:
    def test_valid_year(self, sample_csv):
        records = parse_csv(sample_csv)
        years = [r.year for r in records if r.year]
        assert all(1900 <= y <= 2099 for y in years)

    def test_zero_year_becomes_none(self):
        csv = "Artist,Title,Released\nTest,Test,0\n"
        records = parse_csv(csv)
        assert records[0].year is None

    def test_year_range(self, sample_csv):
        records = parse_csv(sample_csv)
        years = [r.year for r in records if r.year]
        assert min(years) == 1974
        assert max(years) == 2020
