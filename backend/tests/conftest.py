"""Shared test fixtures."""

import os
import sys
import pytest

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

SAMPLE_CSV = """Catalog#,Artist,Title,Label,Format,Rating,Released,release_id,CollectionFolder,Date Added,Collection Media Condition,Collection Sleeve Condition
CAD3208,Grimes (4),Visions,4AD,"LP, Album, Ltd, Lav",,2012,3479888,Uncategorized,2020-05-17 03:39:25,Mint (M),Mint (M)
4AD0211LP,Grimes (4),Miss Anthropocene,4AD,"LP, Album, Ltd, Pin",,2020,15189501,Uncategorized,2021-09-22 19:17:13,Mint (M),Mint (M)
CAD 803,Pixies,Surfer Rosa,4AD,"LP, Album, RE",,2004,10705401,Uncategorized,2019-11-23 02:42:34,,
88843045321,MGMT,Oracular Spectacular,Columbia,"LP, Album, RSD",,2014,5610164,Uncategorized,2019-11-23 02:56:21,Mint (M),Mint (M)
"88883716861, 88883 71686 1",Daft Punk,Random Access Memories,"Columbia, Columbia, Sony Music","2xLP, Album, 180",,2013,4570366,Uncategorized,2018-05-06 17:49:32,,
VEL-2003,Kraftwerk,Autobahn,Vertigo,"LP, Album, San",,1974,8393040,Uncategorized,2019-11-23 03:35:50,Good (G),Good (G)
CJ 40648,Charles Mingus,Mingus Ah Um,Columbia,"LP, Album, RE, RM",,1987,2406012,Uncategorized,2019-11-23 03:04:30,,
"""


@pytest.fixture
def sample_csv():
    return SAMPLE_CSV


@pytest.fixture
def sample_records():
    from data_loader import parse_csv
    return parse_csv(SAMPLE_CSV)


@pytest.fixture
def loaded_mcp(sample_records):
    """Set up MCP server with sample records."""
    from mcp_server import set_records
    set_records(sample_records)
    return sample_records
