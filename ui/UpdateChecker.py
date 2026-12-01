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


def release_download_url(data, tag, version):
    """Accept only uploaded version-matched official archives; prefer 7z."""
    assets = data.get("assets")
    if isinstance(assets, list):
        for extension in (".7z", ".zip"):
            name = "NghiaTypePlugin-" + version + extension
            expected = RELEASES_URL + "/download/" + tag + "/" + name
            for asset in assets:
                if (isinstance(asset, dict) and asset.get("name") == name
                        and asset.get("state") == "uploaded"
                        and asset.get("browser_download_url") == expected):
                    return expected
    return ""


def check_latest_details(installed, opener=None):
    """Return (status, version, release URL, archive URL or empty). No file writes."""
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
            return ("invalid", "", RELEASES_URL, "")
        data = json.loads(raw)
        if not isinstance(data, dict) or data.get("draft") is not False or data.get("prerelease") is not False:
            return ("invalid", "", RELEASES_URL, "")
        tag = data.get("tag_name", "")
        latest = version_tuple(tag)
        version = ".".join(map(str, latest))
        status = "available" if latest > current or (preview and latest == current) else "current" if latest == current else "ahead"
        # Construct from a validated stable tag, never open an arbitrary API-provided URL.
        return (status, version, RELEASES_URL + "/tag/" + tag,
                release_download_url(data, tag, version) if status == "available" else "")
    except HTTPError as exc:
        if exc.code == 404:
            return ("not_found", "", RELEASES_URL, "")
        if exc.code in (403, 429):
            return ("limited", "", RELEASES_URL, "")
        return ("network", "", RELEASES_URL, "")
    except (URLError, OSError):
        return ("network", "", RELEASES_URL, "")
    except (ValueError, TypeError, AttributeError):
        return ("invalid", "", RELEASES_URL, "")


def check_latest(installed, opener=None):
    """Backward-compatible three-field stable release result."""
    return check_latest_details(installed, opener)[:3]
