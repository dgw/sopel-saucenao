"""Business logic for sopel-saucenao plugin"""
from __future__ import annotations

from dataclasses import dataclass

import requests


class SauceNAOError(Exception):
    """Raised when the SauceNAO API returns an error or rate-limit status."""


@dataclass
class SauceMatch:
    similarity: float
    title: str
    author: str | None
    pixiv_url: str | None
    danbooru_url: str | None
    gelbooru_url: str | None
    fallback_url: str | None


def find_sauce(
    api_key: str,
    image_url: str,
    *,
    min_similarity: float = 65.0,
    timeout: float = 15.0,
) -> SauceMatch | None:
    """
    Query SauceNAO by URL; extract Pixiv and Danbooru/Gelbooru links (if
    available) from the highest-similarity result.
    """
    # Using POST to keep the API key out of logs or error output that includes
    # the request URL. If the user is behind a proxy or other intermediary that
    # records request bodies the API key can still be captured, but protecting
    # against MITM is out of scope here. This is enough to prevent Sopel's
    # built-in "unhandled exception" handler from leaking a GET URL containing
    # the `api_key` value.
    r = requests.post(
        "https://saucenao.com/search.php",
        data={
            "api_key": api_key,
            "output_type": 2,  # 2 = JSON
            "db": 999,         # 999 = search all indexes
            "numres": 5,
            "url": image_url,
        },
        timeout=timeout,
    )

    if r.status_code == 429:
        raise SauceNAOError("SauceNAO rate limit exceeded.")
    elif r.status_code >= 400:
        raise SauceNAOError(
            f"HTTP error {r.status_code} from SauceNAO; try again later.")
    try:
        r.raise_for_status()
    except requests.HTTPError:
        raise SauceNAOError(f"Unhandled HTTP error {r.status_code}") from None

    payload = r.json()
    header_status = payload.get("header", {}).get("status", 0)
    if header_status != 0:
        message = payload.get("header", {}).get("message", "Unknown API error")
        raise SauceNAOError(f"SauceNAO error ({header_status}): {message}")

    results = payload.get("results", [])
    if not results:
        return None

    best_item = max(
        results,
        key=lambda item: float(item.get("header", {}).get("similarity", 0.0)),
    )

    similarity = float(best_item.get("header", {}).get("similarity", 0.0))
    if similarity < min_similarity:
        return None

    data = best_item.get("data", {})
    title = data.get("title", "(untitled)")
    author = data.get("member_name") or data.get("creator")

    pixiv_url: str | None = None
    danbooru_url: str | None = None
    gelbooru_url: str | None = None
    fallback_url: str | None = None

    for url in data.get("ext_urls", []):
        lower_url = url.lower()
        if not pixiv_url and "pixiv.net" in lower_url:
            pixiv_url = url
        elif not danbooru_url and "danbooru.donmai.us" in lower_url:
            danbooru_url = url
        elif not gelbooru_url and "gelbooru.com" in lower_url:
            gelbooru_url = url
        elif not fallback_url:
            fallback_url = url

    # Construct Pixiv URL from pixiv_id if not present in ext_urls
    if not pixiv_url and (pixiv_id := data.get("pixiv_id")):
        pixiv_url = f"https://pixiv.net{pixiv_id}"

    return SauceMatch(
        similarity=similarity,
        title=title,
        author=author,
        pixiv_url=pixiv_url,
        danbooru_url=danbooru_url,
        gelbooru_url=gelbooru_url,
        fallback_url=fallback_url,
    )
