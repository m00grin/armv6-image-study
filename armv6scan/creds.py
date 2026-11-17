"""Optional Docker Hub login, read from a file the user creates.

The file holds a Docker Hub personal access token (read-only, public repos is
enough). The scanner reads it, sends it only to Docker Hub's own login
endpoints, and never prints, logs, or caches it.

    ~/.config/armv6-image-study/dockerhub.env   (chmod 600)
    DOCKERHUB_USERNAME=yourname
    DOCKERHUB_TOKEN=dckr_pat_...

Environment variables with the same names take precedence.
"""

import base64
import json
import os
import stat
import urllib.request

PATH = os.path.expanduser("~/.config/armv6-image-study/dockerhub.env")


def dockerhub():
    """Return (username, token) or None."""
    user, tok = os.environ.get("DOCKERHUB_USERNAME"), os.environ.get("DOCKERHUB_TOKEN")
    if not (user and tok) and os.path.exists(PATH):
        mode = os.stat(PATH).st_mode
        if mode & (stat.S_IRWXG | stat.S_IRWXO):
            raise SystemExit(f"{PATH} is readable by other users; run: chmod 600 {PATH}")
        vals = {}
        with open(PATH) as f:
            for line in f:
                if "=" in line and not line.lstrip().startswith("#"):
                    k, v = line.split("=", 1)
                    vals[k.strip()] = v.strip().strip('"').strip("'")
        user = user or vals.get("DOCKERHUB_USERNAME")
        tok = tok or vals.get("DOCKERHUB_TOKEN")
    return (user, tok) if user and tok else None


def basic_header(creds):
    return "Basic " + base64.b64encode(f"{creds[0]}:{creds[1]}".encode()).decode()


def hub_jwt(creds, user_agent):
    """Log in to the Docker Hub web API (search, tags). Returns a bearer token."""
    req = urllib.request.Request(
        "https://hub.docker.com/v2/auth/token",
        data=json.dumps({"identifier": creds[0], "secret": creds[1]}).encode(),
        headers={"Content-Type": "application/json", "User-Agent": user_agent}, method="POST")
    body = json.load(urllib.request.urlopen(req, timeout=60))
    return body.get("access_token") or body.get("token")
