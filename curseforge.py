"""CurseForge metadata checks for the Public Minecraft Bot."""

from dataclasses import dataclass
from http.client import HTTPSConnection
import json
import re
from urllib.parse import urlsplit


class Unavailable(ValueError):
    """The request cannot proceed with this manifest or provider response."""


@dataclass(frozen=True)
class Artifact:
    project_id: int
    file_id: int
    filename: str
    size: int
    sha1: str


def check_id(value):
    if type(value) is not int or not 0 < value < 10**12:
        raise Unavailable("Expected a positive project or file ID")
    return value


def metadata_client(api_key):
    """Build a backend-only lookup. The key is sent only to the API host."""
    if not api_key or not api_key.isascii() or not api_key.isprintable():
        raise Unavailable("Missing or invalid API key")

    def lookup(project, file_id):
        route = f"/v1/mods/{check_id(project)}/files/{check_id(file_id)}"
        client = HTTPSConnection("api.curseforge.com", timeout=15)
        try:
            client.request("GET", route, headers={
                "Accept": "application/json",
                "User-Agent": "PublicMinecraftBot/1.0",
                "x-api-key": api_key,
            })
            response = client.getresponse()
            if response.status != 200:
                raise Unavailable(f"Metadata request failed ({response.status})")
            data = response.read(1_048_577)
            if len(data) > 1_048_576:
                raise Unavailable("Oversized metadata response")
            return json.loads(data)["data"]
        finally:
            client.close()

    return lookup


def validate(record, project, file_id, game):
    if (record.get("gameId"), record.get("modId"), record.get("id")) != (
        432, project, file_id
    ):
        raise Unavailable("The file does not match the requested project")
    if record.get("isAvailable") is not True:
        raise Unavailable("File unavailable")
    location = urlsplit(record.get("downloadUrl") or "")
    if location.scheme != "https" or location.netloc not in {
        "edge.forgecdn.net", "mediafilez.forgecdn.net", "media.forgecdn.net"
    } or not location.path or location.fragment:
        raise Unavailable("No supported download location")
    versions = record.get("gameVersions", [])
    if not isinstance(versions, list) or game not in versions or "Fabric" not in versions:
        raise Unavailable("File version or loader mismatch")
    name = record.get("fileName", "")
    if not re.fullmatch(r"[a-zA-Z0-9_+.-]{1,160}\.jar", name):
        raise Unavailable("Unsupported server artifact")
    size = record.get("fileLength")
    if type(size) is not int or not 0 < size <= 64 * 1024**2:
        raise Unavailable("Invalid artifact size")
    hashes = [h["value"] for h in record.get("hashes", []) if h.get("algo") == 1]
    if len(hashes) != 1 or not re.fullmatch("[0-9a-fA-F]{40}", hashes[0]):
        raise Unavailable("Missing or ambiguous file checksum")
    return Artifact(project, file_id, name, size, hashes[0].lower())


def inventory(manifest, game, loader, lookup):
    """Return all required file records or raise before any installation."""
    if manifest.get("manifestType") != "minecraftModpack" or manifest.get("manifestVersion") != 1:
        raise Unavailable("Unsupported manifest")
    target = manifest["minecraft"]
    loaders = target["modLoaders"]
    if (target["version"] != game or len(loaders) != 1
            or loaders[0].get("primary") is not True
            or loaders[0].get("id") != f"fabric-{loader}"):
        raise Unavailable("Pack version or loader mismatch")
    files = manifest["files"]
    if not isinstance(files, list) or not 1 <= len(files) <= 400:
        raise Unavailable("Invalid file count")
    items = {}
    for entry in files:
        if entry.get("required") is False:
            continue
        project = check_id(entry["projectID"])
        file_id = check_id(entry["fileID"])
        if project in items:
            raise Unavailable("Duplicate project")
        items[project] = validate(lookup(project, file_id), project, file_id, game)
    if not items or sum(item.size for item in items.values()) > 512 * 1024**2:
        raise Unavailable("Empty or oversized inventory")
    return tuple(items.values())
