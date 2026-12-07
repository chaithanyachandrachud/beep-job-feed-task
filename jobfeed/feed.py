"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import os
import json
import re
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

CITY_ALIASES = {"bangalore": "Bengaluru", "gurgaon": "Gurugram", "delhi": "New Delhi", "navi mumbai": "Mumbai"}

def load(path="data/jobs.json"):
    with open(path) as f:
        return json.load(f)
    
def normalize_city(city):
    c = str(city or "").strip()

    if not c:
        return ""

    return CITY_ALIASES.get(c.casefold(), c.title())

def min_years(experience):
    """Smallest number of years a post accepts."""
    e = str(experience or "").lower()

    if "fresher" in e or "intern" in e:
        return 0

    nums = re.findall(r"\d+", e)

    return min(map(int, nums)) if nums else None

def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job["experience"])
    return y is not None and y <= 1

def dedupe(jobs):
    """Remove duplicates using normalized job details and URLs."""

    seen = set()
    out = []

    for job in jobs:
        url = str(job.get("url", "")).strip()

        if url:
            parts = urlsplit(url)

            clean_query = [
                (key, value)
                for key, value in parse_qsl(parts.query)
                if not key.casefold().startswith("utm_")
                and key.casefold() not in {"fbclid", "gclid"}
            ]

            clean_url = urlunsplit((
                parts.scheme.casefold(),
                parts.netloc.casefold(),
                parts.path,
                urlencode(clean_query),
                ""
            ))
        else:
            clean_url = ""

        key = (
            str(job.get("company", "")).strip().casefold(),
            str(job.get("title", "")).strip().casefold(),
            normalize_city(job.get("city")).casefold(),
            clean_url
        )

        if key not in seen:
            seen.add(key)
            out.append(job)

    return out

def fresher_feed(jobs):
    return [dict(j, city=normalize_city(j["city"])) for j in dedupe(jobs) if is_fresher(j)]

def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Filter jobs by city and role, then sort newest first."""

    if fresher_only:
        results = fresher_feed(jobs)
    else:
        results = [
            dict(j, city=normalize_city(j.get("city")))
            for j in dedupe(jobs)
        ]

    if city:
        selected_city = normalize_city(city).casefold()

        results = [
            job for job in results
            if normalize_city(job.get("city")).casefold() == selected_city
        ]

    if role_contains:
        role = role_contains.strip().casefold()

        results = [
            job for job in results
            if role in str(job.get("title", "")).casefold()
        ]

    return sorted(
        results,
        key=lambda job: str(job.get("posted_on", "")),
        reverse=True
    )

from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs


class JobFeedHandler(BaseHTTPRequestHandler):

    def do_GET(self):

        parsed_url = urlsplit(self.path)

        if parsed_url.path != "/jobs":
            self.send_error(404, "Endpoint not found")
            return

        params = parse_qs(parsed_url.query)

        city = params.get("city", [None])[0]
        role = params.get("q", [None])[0]

        data_path = Path(__file__).resolve().parent.parent / "data" / "jobs.json"

        jobs = load(data_path)

        results = search(
            jobs,
            city=city,
            role_contains=role,
            fresher_only=True
        )

        response = json.dumps(results, indent=2).encode("utf-8")

        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()

        self.wfile.write(response)


def main():
    port = int(os.environ.get("PORT", 8000))

    server = HTTPServer(("0.0.0.0", port), JobFeedHandler)

    print(f"Job Feed API running on port {port}")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()