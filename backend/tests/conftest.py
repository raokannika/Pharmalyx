import sys
import asyncio
from pathlib import Path
import pytest

backend_dir = Path(__file__).parent.parent.resolve()

if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from config import settings
from database.connection import init_database


@pytest.fixture(autouse=True)
def isolate_test_database(tmp_path):
    """
    Ensure every test runs against an isolated, fresh temporary SQLite database.
    Prevents tests from modifying backend/data/pharmalyx.db or depending on accumulated state.
    """
    original_db_path = settings.SQLITE_DB_PATH
    temp_db_file = tmp_path / "test_pharmalyx.db"
    settings.SQLITE_DB_PATH = str(temp_db_file)

    # Initialize schema in the temporary database
    asyncio.run(init_database(str(temp_db_file)))

    yield str(temp_db_file)

    # Restore original settings
    settings.SQLITE_DB_PATH = original_db_path

