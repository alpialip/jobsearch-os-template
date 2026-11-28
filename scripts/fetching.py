"""Resilient fetch: retry with backoff, optional proxy.

`requester` is injectable so tests never hit the network. A non-200 response
is treated as a retryable failure. `backoff=0.0` keeps tests instant.
`fetch_json` returns parsed JSON; `fetch_text` returns the raw body (e.g. the
Personio XML feed).
"""
import time

import requests

UA = {"User-Agent": "jobsearch-os/0.2 (personal job search; contact via application form)"}


def _fetch(url, extract, *, params, requester, retries, backoff, proxy, timeout):
    proxies = {"http": proxy, "https": proxy} if proxy else None
    last = None
    for attempt in range(1, retries + 1):
        try:
            kw = {"headers": UA, "timeout": timeout}
            if params is not None:
                kw["params"] = params
            if proxies is not None:
                kw["proxies"] = proxies
            resp = requester(url, **kw)
            status = getattr(resp, "status_code", 200)
            if status != 200:
                raise requests.HTTPError(f"HTTP {status} for {url}")
            return extract(resp)
        except Exception as e:  # noqa: BLE001 - any transport/HTTP error is retryable
            last = e
            if attempt < retries and backoff:
                time.sleep(backoff * attempt)
    raise last


def fetch_json(url, *, params=None, requester=requests.get, retries=3, backoff=0.0,
               proxy=None, timeout=20):
    return _fetch(url, lambda r: r.json(), params=params, requester=requester,
                  retries=retries, backoff=backoff, proxy=proxy, timeout=timeout)


def fetch_text(url, *, params=None, requester=requests.get, retries=3, backoff=0.0,
               proxy=None, timeout=20):
    return _fetch(url, lambda r: r.text, params=params, requester=requester,
                  retries=retries, backoff=backoff, proxy=proxy, timeout=timeout)
