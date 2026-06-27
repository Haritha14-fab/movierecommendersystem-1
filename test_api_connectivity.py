#!/usr/bin/env python3
"""
Test API connectivity for TMDb and OMDb endpoints.
Run this to diagnose API configuration issues.

Usage:
    python test_api_connectivity.py
"""

import os
import sys
import logging
from typing import Optional

import requests
from dotenv import load_dotenv

# Load .env
load_dotenv(override=False, verbose=False)

# Setup logging
logging.basicConfig(
    level=logging.DEBUG,
    format="%(levelname)s: %(message)s"
)
logger = logging.getLogger(__name__)

# Configuration
TMDB_API_KEY = os.environ.get("TMDB_API_KEY", "").strip()
OMDB_API_KEY = os.environ.get("OMDB_API_KEY", "").strip()
TMDB_SEARCH_URL = "https://api.themoviedb.org/3/search/movie"
OMDB_API_URL = "https://www.omdbapi.com/"

# Test movie
TEST_MOVIE = "Toy Story"


def test_tmdb_api() -> bool:
    """Test TMDb API connectivity and validity."""
    print("\n" + "=" * 60)
    print("TEST 1: TMDb API")
    print("=" * 60)

    if not TMDB_API_KEY:
        print("❌ TMDB_API_KEY is not set in .env file")
        print("   → Get a free key from: https://www.themoviedb.org/settings/api")
        return False

    print(f"✓ TMDB_API_KEY found: {TMDB_API_KEY[:8]}...")

    try:
        print(f"\nSearching for '{TEST_MOVIE}' on TMDb...")
        response = requests.get(
            TMDB_SEARCH_URL,
            params={
                "api_key": TMDB_API_KEY,
                "query": TEST_MOVIE,
                "include_adult": "false",
            },
            timeout=8,
        )
        response.raise_for_status()
        data = response.json()

        if data.get("status_code") == 401:
            print("❌ TMDb API Key is INVALID (401 Unauthorized)")
            print("   → Verify your API key at: https://www.themoviedb.org/settings/api")
            return False

        results = data.get("results", [])
        if not results:
            print(f"❌ No results found for '{TEST_MOVIE}'")
            return False

        movie = results[0]
        print(f"✓ SUCCESS: Found '{movie.get('title')}' (ID: {movie.get('id')})")
        print(f"  Release Date: {movie.get('release_date', 'N/A')}")
        print(f"  Vote Average: {movie.get('vote_average', 'N/A')}")
        return True

    except requests.exceptions.Timeout:
        print("❌ TMDb API request TIMED OUT")
        print("   → Check your internet connection")
        return False
    except requests.exceptions.ConnectionError:
        print("❌ Could not CONNECT to TMDb API")
        print("   → Check your internet connection")
        return False
    except Exception as exc:
        print(f"❌ TMDb API test failed: {exc}")
        return False


def test_omdb_api() -> bool:
    """Test OMDb API connectivity and validity."""
    print("\n" + "=" * 60)
    print("TEST 2: OMDb API")
    print("=" * 60)

    if not OMDB_API_KEY:
        print("❌ OMDB_API_KEY is not set in .env file")
        print("   → Get a free key from: http://www.omdbapi.com/apikey.aspx")
        return False

    print(f"✓ OMDB_API_KEY found: {OMDB_API_KEY[:8]}...")

    try:
        print(f"\nLooking up '{TEST_MOVIE}' on OMDb...")
        response = requests.get(
            OMDB_API_URL,
            params={
                "apikey": OMDB_API_KEY,
                "t": TEST_MOVIE,
            },
            timeout=8,
        )
        response.raise_for_status()
        data = response.json()

        if data.get("Response") == "False":
            error = data.get("Error", "Unknown error")
            if "No API key provided" in error or "Invalid API key" in error:
                print("❌ OMDb API Key is INVALID or missing")
                print("   → Verify your API key at: http://www.omdbapi.com/apikey.aspx")
                return False
            else:
                print(f"❌ OMDb lookup failed: {error}")
                return False

        print(f"✓ SUCCESS: Found '{data.get('Title')}' ({data.get('Year')})")
        print(f"  IMDb Rating: {data.get('imdbRating', 'N/A')}")
        print(f"  Director: {data.get('Director', 'N/A')}")
        print(f"  Genre: {data.get('Genre', 'N/A')}")
        return True

    except requests.exceptions.Timeout:
        print("❌ OMDb API request TIMED OUT")
        print("   → Check your internet connection")
        return False
    except requests.exceptions.ConnectionError:
        print("❌ Could not CONNECT to OMDb API")
        print("   → Check your internet connection")
        return False
    except Exception as exc:
        print(f"❌ OMDb API test failed: {exc}")
        return False


def test_both_apis_together() -> bool:
    """Test that both APIs work together for a real scenario."""
    print("\n" + "=" * 60)
    print("TEST 3: Combined Metadata Lookup (Real Scenario)")
    print("=" * 60)

    # Try OMDb first
    print(f"\nLooking up '{TEST_MOVIE}' (OMDb first, TMDb fallback)...")
    try:
        # Try OMDb
        omdb_response = requests.get(
            OMDB_API_URL,
            params={
                "apikey": OMDB_API_KEY,
                "t": TEST_MOVIE,
            },
            timeout=8,
        )
        omdb_data = omdb_response.json()

        if omdb_data.get("Response") != "False":
            print(f"✓ OMDb provided: {omdb_data.get('Title')} ({omdb_data.get('Year')})")
            print(f"  - Director: {omdb_data.get('Director', 'N/A')}")
            print(f"  - Plot: {omdb_data.get('Plot', 'N/A')[:60]}...")
            return True

        print("✗ OMDb failed, trying TMDb fallback...")

        # Try TMDb as fallback
        tmdb_response = requests.get(
            TMDB_SEARCH_URL,
            params={
                "api_key": TMDB_API_KEY,
                "query": TEST_MOVIE,
            },
            timeout=8,
        )
        tmdb_data = tmdb_response.json()
        results = tmdb_data.get("results", [])

        if results:
            movie = results[0]
            print(f"✓ TMDb fallback worked: {movie.get('title')} ({movie.get('release_date')})")
            print(f"  - Overview: {movie.get('overview', 'N/A')[:60]}...")
            return True

        print("❌ Both APIs failed to provide metadata")
        return False

    except Exception as exc:
        print(f"❌ Combined lookup failed: {exc}")
        return False


def main():
    """Run all tests and provide summary."""
    print("\n" + "🎬 " * 20)
    print("MOVIE RECOMMENDATION SYSTEM - API CONNECTIVITY TEST")
    print("🎬 " * 20)

    # Check .env file
    env_path = ".env"
    if not os.path.exists(env_path):
        print(f"\n⚠️  .env file not found at {os.path.abspath(env_path)}")
        print("   Please create a .env file with your API keys.")
        return False

    print(f"\n✓ Found .env file at {os.path.abspath(env_path)}")

    # Run tests
    tmdb_ok = test_tmdb_api()
    omdb_ok = test_omdb_api()
    combined_ok = test_both_apis_together() if (tmdb_ok and omdb_ok) else False

    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"TMDb API:        {'✓ PASS' if tmdb_ok else '✗ FAIL'}")
    print(f"OMDb API:        {'✓ PASS' if omdb_ok else '✗ FAIL'}")
    print(f"Combined:        {'✓ PASS' if combined_ok else '✗ SKIP' if not (tmdb_ok and omdb_ok) else '✗ FAIL'}")

    if tmdb_ok and omdb_ok:
        print("\n✅ ALL TESTS PASSED! Your API keys are valid and working.")
        print("   Your Movie Recommendation System is ready to use.")
        return True
    else:
        print("\n❌ TESTS FAILED! Please fix the issues above:")
        if not tmdb_ok:
            print("   1. Get TMDb API key: https://www.themoviedb.org/settings/api")
        if not omdb_ok:
            print("   2. Get OMDb API key: http://www.omdbapi.com/apikey.aspx")
        print("   3. Add keys to .env file")
        print("   4. Run this test again")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
