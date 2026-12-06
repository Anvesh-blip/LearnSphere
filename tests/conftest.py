import os
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

# Get the separate test database URL
TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")

if not TEST_DATABASE_URL:
    raise RuntimeError("TEST_DATABASE_URL is missing from .env")

# Make the application use the test database during pytest
os.environ["DATABASE_URL"] = TEST_DATABASE_URL