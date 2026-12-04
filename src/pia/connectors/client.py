"""HTTP connectors for HiBob, Ashby, Peakon and the FP&A plan.

Each connector calls the vendor's endpoint with its own auth (HiBob service user, Ashby API key, Peakon token) and
returns the raw payload; ``normalise.model`` turns the set into the people model. Base URLs and secrets come from the
environment, so the same code reads the mock vendors in this repo or the real ones.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

import httpx


@dataclass
class Endpoints:
    hibob: str = os.environ.get("HIBOB_URL", "http://localhost:8000/mock/hibob")
    ashby: str = os.environ.get("ASHBY_URL", "http://localhost:8000/mock/ashby")
    peakon: str = os.environ.get("PEAKON_URL", "http://localhost:8000/mock/peakon")
    fpa: str = os.environ.get("FPA_URL", "http://localhost:8000/mock/fpa")


def _auth(system: str) -> dict:
    if system == "hibob" and os.environ.get("HIBOB_SERVICE_USER"):
        return {"auth": (os.environ["HIBOB_SERVICE_USER"], os.environ.get("HIBOB_TOKEN", ""))}
    if system == "ashby" and os.environ.get("ASHBY_API_KEY"):
        return {"auth": (os.environ["ASHBY_API_KEY"], "")}
    if system == "peakon" and os.environ.get("PEAKON_TOKEN"):
        return {"headers": {"Authorization": f"Bearer {os.environ['PEAKON_TOKEN']}"}}
    return {}


def fetch_all(client: httpx.Client | None = None, ep: Endpoints | None = None, as_of: str | None = None) -> dict:
    """Pull every payload the people model needs. ``client`` lets tests pass an in-process client; ``as_of`` is only
    understood by the mock vendors (the real ones return today's state)."""
    ep = ep or Endpoints()
    c = client or httpx.Client(timeout=30)
    q = {"as_of": as_of} if as_of else {}

    def post(base: str, path: str, system: str, body: dict | None = None) -> dict:
        r = c.post(f"{base}{path}", json=body or {}, params=q, **_auth(system))
        r.raise_for_status()
        return r.json()

    def get(base: str, path: str, system: str) -> dict:
        r = c.get(f"{base}{path}", params=q, **_auth(system))
        r.raise_for_status()
        return r.json()

    return {
        "hibob": post(ep.hibob, "/v1/people/search", "hibob", {"showInactive": True, "fields": ["root.id", "work", "home", "internal"]}),
        "ashby_jobs": post(ep.ashby, "/job.list", "ashby", {"includeClosed": True}),
        "ashby_applications": post(ep.ashby, "/application.list", "ashby"),
        "ashby_offers": post(ep.ashby, "/offer.list", "ashby"),
        "peakon_segments": get(ep.peakon, "/v1/segments", "peakon"),
        "peakon_scores": get(ep.peakon, "/v1/engagement/scores", "peakon"),
        "fpa": get(ep.fpa, "/requisitions", "fpa"),
    }
