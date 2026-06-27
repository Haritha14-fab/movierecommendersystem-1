#!/usr/bin/env python3
"""Quick diagnostic of API configuration without network calls."""
import os
from dotenv import load_dotenv

load_dotenv(override=False)

TMDB_KEY = os.environ.get("TMDB_API_KEY", "").strip()
OMDB_KEY = os.environ.get("OMDB_API_KEY", "").strip()

print("\n📋 API CONFIGURATION DIAGNOSTIC\n")
print(f"TMDB_API_KEY:  {'❌ NOT SET' if not TMDB_KEY or TMDB_KEY == 'your_tmdb_key' else '✓ SET'}")
if TMDB_KEY and TMDB_KEY != 'your_tmdb_key':
    print(f"              {TMDB_KEY[:10]}...")
else:
    print("              → Get one: https://www.themoviedb.org/settings/api")

print(f"\nOMDB_API_KEY:  {'❌ NOT SET' if not OMDB_KEY or OMDB_KEY == 'your_omdb_key' else '✓ SET'}")
if OMDB_KEY and OMDB_KEY != 'your_omdb_key':
    print(f"              {OMDB_KEY[:10]}...")
else:
    print("              → Get one: http://www.omdbapi.com/apikey.aspx")

print("\n" + "="*50)
if (TMDB_KEY and TMDB_KEY != 'your_tmdb_key' and 
    OMDB_KEY and OMDB_KEY != 'your_omdb_key'):
    print("✅ READY: Both API keys are configured!")
    print("   Run the Flask app to test metadata fetching.")
else:
    print("❌ INCOMPLETE: Add both API keys to .env file")
print("="*50 + "\n")
