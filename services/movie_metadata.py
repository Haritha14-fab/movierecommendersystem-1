"""Movie metadata lookup.

Primary: OMDb (title + optional year)
Fallback: TMDb (search + details)

Return value is shaped to match OMDb keys used by templates:
- imdbRating
- Genre
- Director
- Actors
- Plot
"""

import logging
import re
from typing import Optional

import requests

from config import Config

logger = logging.getLogger(__name__)


def _split_title_and_year(raw_title: str) -> tuple[str, Optional[str]]:
    """Extract trailing (YYYY) if present."""
    raw = (raw_title or "").strip()
    year_match = re.search(r"\s*\((\d{4})\)\s*$", raw)
    year = year_match.group(1) if year_match else None
    title_without_year = re.sub(r"\s*\(\d{4}\)\s*$", "", raw).strip() or raw
    return title_without_year, year


def _omdb_lookup(movie_title: str, year: Optional[str] = None) -> dict | None:
    if not Config.OMDB_API_KEY:
        logger.debug("OMDb lookup skipped: OMDB_API_KEY not configured")
        return None

    params = {"apikey": Config.OMDB_API_KEY, "t": movie_title}
    if year:
        params["y"] = year

    try:
        logger.debug(f"Fetching OMDb metadata for '{movie_title}' (year={year})")
        response = requests.get(Config.OMDB_API_URL, params=params, timeout=8)
        response.raise_for_status()
        payload = response.json() or {}

        # OMDb returns Response="False" on miss.
        if payload.get("Response") == "False":
            logger.debug(f"OMDb: Movie '{movie_title}' not found")
            return None

        logger.debug(f"OMDb: Successfully fetched metadata for '{movie_title}'")
        return payload
    except requests.RequestException as exc:
        logger.warning(
            "OMDb metadata lookup failed for '%s' with year=%s: %s",
            movie_title,
            year,
            exc,
        )
        return None


def _search_tmdb_movie(movie_title: str) -> Optional[int]:
    """Return TMDb movie_id for the best match."""
    if not Config.TMDB_API_KEY:
        logger.debug("TMDb search skipped: TMDB_API_KEY not configured")
        return None

    try:
        logger.debug(f"Searching TMDb for '{movie_title}'")
        resp = requests.get(
            Config.TMDB_SEARCH_URL,
            params={
                "api_key": Config.TMDB_API_KEY,
                "query": movie_title,
                "include_adult": "false",
            },
            timeout=8,
        )
        resp.raise_for_status()
        results = resp.json().get("results", []) or []
        if not results:
            logger.debug(f"TMDb: No results found for '{movie_title}'")
            return None

        # Prefer highest vote_average then popularity.
        results_sorted = sorted(
            results,
            key=lambda r: (r.get("vote_average", 0), r.get("popularity", 0)),
            reverse=True,
        )
        movie_id = results_sorted[0].get("id")
        logger.debug(f"TMDb: Found '{movie_title}' with ID {movie_id}")
        return movie_id
    except requests.RequestException as exc:
        logger.warning("TMDb search failed for '%s': %s", movie_title, exc)
        return None


def _tmdb_details_to_omdb_shape(movie_id: int) -> dict | None:
    """Fetch TMDb details and map to OMDb-like keys."""
    if not Config.TMDB_API_KEY:
        return None

    tmdb_details_url = f"https://api.themoviedb.org/3/movie/{movie_id}"
    tmdb_credits_url = f"https://api.themoviedb.org/3/movie/{movie_id}/credits"
    tmdb_videos_url = f"https://api.themoviedb.org/3/movie/{movie_id}/videos"

    try:
        # Details
        details_resp = requests.get(
            tmdb_details_url,
            params={"api_key": Config.TMDB_API_KEY, "language": "en-US"},
            timeout=8,
        )
        details_resp.raise_for_status()
        details = details_resp.json() or {}

        # Credits (for director + actors + writers)
        credits_resp = requests.get(
            tmdb_credits_url,
            params={"api_key": Config.TMDB_API_KEY, "language": "en-US"},
            timeout=8,
        )
        credits_resp.raise_for_status()
        credits = credits_resp.json() or {}

        # Videos (for trailer)
        videos_resp = requests.get(
            tmdb_videos_url,
            params={"api_key": Config.TMDB_API_KEY, "language": "en-US"},
            timeout=8,
        )
        videos_resp.raise_for_status()
        videos = videos_resp.json() or {}

        # Director
        director_names = []
        for crew in credits.get("crew", []) or []:
            if crew.get("job") == "Director":
                name = crew.get("name")
                if name:
                    director_names.append(name)
        director = ", ".join(director_names) if director_names else "N/A"

        # Writers
        writer_names = []
        for crew in credits.get("crew", []) or []:
            if crew.get("job") in ("Writer", "Screenplay", "Original Story"):
                name = crew.get("name")
                if name and name not in writer_names:
                    writer_names.append(name)
        writers = ", ".join(writer_names[:3]) if writer_names else "N/A"

        # Actors (top billed)
        cast = credits.get("cast", []) or []
        actor_names = [c.get("name") for c in cast[:6] if c.get("name")]
        actors = ", ".join(actor_names) if actor_names else "N/A"

        # Genres
        genre_list = details.get("genres", []) or []
        genres = ", ".join([g.get("name") for g in genre_list if g.get("name")])
        genres = genres if genres else "N/A"

        # Runtime
        runtime = details.get("runtime", 0)
        runtime_str = f"{runtime} min" if runtime > 0 else "N/A"

        # Release Date
        release_date = details.get("release_date", "N/A")

        # Production Companies
        prod_companies = details.get("production_companies", []) or []
        prod_company_names = [pc.get("name") for pc in prod_companies[:3] if pc.get("name")]
        production_companies = ", ".join(prod_company_names) if prod_company_names else "N/A"

        # Budget
        budget = details.get("budget", 0)
        budget_str = f"${budget:,}" if budget > 0 else "N/A"

        # Revenue
        revenue = details.get("revenue", 0)
        revenue_str = f"${revenue:,}" if revenue > 0 else "N/A"

        # Language
        languages = details.get("spoken_languages", []) or []
        lang_names = [lang.get("english_name") for lang in languages[:1] if lang.get("english_name")]
        language = lang_names[0] if lang_names else "N/A"

        # Backdrop
        backdrop = details.get("backdrop_path") or ""

        # Trailer
        trailer_url = ""
        for video in videos.get("results", []) or []:
            if video.get("type") == "Trailer" and video.get("site") == "YouTube":
                trailer_url = f"https://www.youtube.com/watch?v={video.get('key')}"
                break

        # Plot
        plot = details.get("overview") or ""

        # imdbRating: TMDb doesn't provide IMDb rating reliably without extra endpoints.
        # Keep key for template compatibility; show N/A when missing.
        return {
            "imdbRating": "N/A",
            "Genre": genres,
            "Director": director,
            "Writers": writers,
            "Actors": actors,
            "Plot": plot or "No description available.",
            "Runtime": runtime_str,
            "Release_Date": release_date,
            "Production_Companies": production_companies,
            "Budget": budget_str,
            "Revenue": revenue_str,
            "Language": language,
            "Backdrop": backdrop,
            "Trailer": trailer_url,
        }

    except requests.RequestException as exc:
        logger.warning("TMDb details fetch failed for movie_id=%s: %s", movie_id, exc)
        return None


def fetch_movie_details(movie_title: str) -> dict:
    """Return plot, cast, and rating metadata for a movie title."""

    if not movie_title:
        logger.debug("fetch_movie_details called with empty title")
        return {}

    raw_title = movie_title.strip()
    title_without_year, year = _split_title_and_year(raw_title)
    logger.debug(f"Fetching details for '{movie_title}' (normalized: '{title_without_year}', year: {year})")

    # OMDb-first: try year-aware, then no-year, then full string.
    if year:
        logger.debug(f"Attempting OMDb lookup with year filter: {year}")
        payload = _omdb_lookup(title_without_year, year=year)
        if payload:
            logger.info(f"✓ Metadata found (OMDb with year): {movie_title}")
            return payload

    logger.debug(f"Attempting OMDb lookup without year")
    payload = _omdb_lookup(title_without_year, year=None)
    if payload:
        logger.info(f"✓ Metadata found (OMDb): {movie_title}")
        return payload

    logger.debug(f"Attempting OMDb lookup with full raw title")
    payload = _omdb_lookup(raw_title, year=None)
    if payload:
        logger.info(f"✓ Metadata found (OMDb raw): {movie_title}")
        return payload

    # TMDb fallback when OMDb fails.
    logger.debug(f"OMDb failed, attempting TMDb fallback...")
    tmdb_id = _search_tmdb_movie(title_without_year)
    if tmdb_id:
        logger.debug(f"Fetching TMDb details for movie_id {tmdb_id}")
        tmdb_payload = _tmdb_details_to_omdb_shape(tmdb_id)
        if tmdb_payload:
            logger.info(f"✓ Metadata found (TMDb): {movie_title}")
            return tmdb_payload

    logger.warning(f"✗ No metadata found for '{movie_title}' (OMDb and TMDb both failed)")
    return {}


