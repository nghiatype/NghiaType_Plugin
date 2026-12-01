# -*- coding: utf-8 -*-
"""Read-only GitHub stable-release check. No FontLab or Qt access here."""
import json
import re
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

REPOSITORY = "https://github.com/nghiatype/NghiaType_Plugin"
RELEASES_URL = REPOSITORY + "/releases"
API_URL = "https://api.github.com/repos/nghiatype/NghiaType_Plugin/releases/latest"
MAX_BYTES = 1024 * 1024


def version_tuple(value):
    # Stable SemVer only, with optional v prefix; never interpret a beta as stable.
    match = re.fullmatch(r"[vV]?(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", str(value))
    if not match:
        raise ValueError("Expected a stable version tag such as v2.0.0")
    return tuple(int(part) for part in match.groups())


def check_latest(installed, opener=None):
    """Return (status, version, browser URL). Does not download or install files."""
    try:
        # The installed build can be a preview; remote releases remain stable-only.
        preview = re.fullmatch(r"([vV]?\d+\.\d+\.\d+)-(?:alpha|beta|rc)\.[1-9][0-9]*", str(installed))
        current = version_tuple(preview.group(1) if preview else installed)
        request = Request(API_URL, headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "NghiaType-Plugin/" + str(installed),
        })
        with (opener or urlopen)(request, timeout=8) as response:
            raw = response.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            return ("invalid", "", RELEASES_URL)
        data = json.loads(raw)
        if not isinstance(data, dict) or data.get("draft") is not False or data.get("prerelease") is not False:
            return ("invalid", "", RELEASES_URL)
        tag = data.get("tag_name", "")
        latest = version_tuple(tag)
        version = ".".join(map(str, latest))
        status = "available" if latest > current or (preview and latest == current) else "current" if latest == current else "ahead"
        # Construct from a validated stable tag, never open an arbitrary API-provided URL.
        return (status, version, RELEASES_URL + "/tag/" + tag)
    except HTTPError as exc:
        if exc.code == 404:
            return ("not_found", "", RELEASES_URL)
        if exc.code in (403, 429):
            return ("limited", "", RELEASES_URL)
        return ("network", "", RELEASES_URL)
    except (URLError, OSError):
        return ("network", "", RELEASES_URL)
    except (ValueError, TypeError, AttributeError):
        return ("invalid", "", RELEASES_URL)
