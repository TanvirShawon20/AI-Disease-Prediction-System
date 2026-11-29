from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


# ============================================================
# GitHub Release Configuration
# ============================================================

GITHUB_OWNER = "TanvirShawon20"
GITHUB_REPO = "AI-Disease-Prediction-Model-Artifacts"
RELEASE_TAG = "model-v1.0.1"
ASSET_NAME = "disease_prediction_model.pkl"

EXPECTED_SHA256 = (
    "8CA3B93D6C9A07E364F8FAF48698C1E981B1F03117A14B6C398843992DAE25DA"
)

API_BASE = "https://api.github.com"

PROJECT_ROOT = Path(__file__).resolve().parents[1]

MODEL_PATH = (
    PROJECT_ROOT
    / "models"
    / ASSET_NAME
)


# ============================================================
# Secure Redirect Handling
# ============================================================

class SafeRedirectHandler(HTTPRedirectHandler):
    """Prevent the GitHub token from being forwarded to another host."""

    def redirect_request(
        self, req, fp, code, msg, headers, newurl
    ):
        redirected = super().redirect_request(
            req, fp, code, msg, headers, newurl
        )

        if redirected:
            old_host = urlsplit(req.full_url).netloc.lower()
            new_host = urlsplit(newurl).netloc.lower()

            if old_host != new_host:
                redirected.remove_header("Authorization")

        return redirected


OPENER = build_opener(SafeRedirectHandler())


# ============================================================
# GitHub Request
# ============================================================

def github_get(url: str, token: str, accept: str):
    request = Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": accept,
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "AI-Disease-Prediction-System",
        },
    )

    try:
        with OPENER.open(request, timeout=120) as response:
            return response.read(), response.headers.get(
                "Content-Type", ""
            )

    except HTTPError as error:
        if error.code in (401, 403):
            raise RuntimeError(
                "GitHub authentication failed. Check your token "
                "and its repository Contents: Read permission."
            ) from error

        if error.code == 404:
            raise RuntimeError(
                "GitHub release or model asset not found. "
                "Check the private repository, release tag, "
                "and uploaded asset name."
            ) from error

        raise RuntimeError(
            f"GitHub request failed with HTTP {error.code}."
        ) from error

    except URLError as error:
        raise RuntimeError(
            f"Network connection failed: {error.reason}"
        ) from error


# ============================================================
# SHA-256 Verification
# ============================================================

def calculate_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


# ============================================================
# Download Model
# ============================================================

def download_model() -> None:
    token = os.getenv("MODEL_GITHUB_TOKEN")

    if not token:
        raise RuntimeError(
            "MODEL_GITHUB_TOKEN environment variable is missing."
        )

    release_url = (
        f"{API_BASE}/repos/{GITHUB_OWNER}/{GITHUB_REPO}"
        f"/releases/tags/{RELEASE_TAG}"
    )

    print("=" * 60)
    print("AI DISEASE PREDICTION - MODEL DOWNLOAD")
    print("=" * 60)

    # Retrieve private release metadata.
    release_data, _ = github_get(
        release_url,
        token,
        "application/vnd.github+json",
    )

    release = json.loads(release_data)

    if release.get("tag_name") != RELEASE_TAG:
        raise RuntimeError("Unexpected GitHub release tag.")

    # Find the exact model asset.
    assets = release.get("assets", [])

    matching_assets = [
        asset
        for asset in assets
        if asset.get("name") == ASSET_NAME
    ]

    if not matching_assets:
        raise RuntimeError(
            f"Release does not contain {ASSET_NAME}."
        )

    asset = matching_assets[0]

    if asset.get("state") != "uploaded":
        raise RuntimeError("The GitHub release asset is not uploaded.")

    asset_url = asset.get("url", "")

    expected_prefix = (
        f"{API_BASE}/repos/{GITHUB_OWNER}/{GITHUB_REPO}"
        "/releases/assets/"
    )

    if not asset_url.startswith(expected_prefix):
        raise RuntimeError("Unexpected GitHub asset download URL.")

    print("Release found:", RELEASE_TAG)
    print("Model asset:", ASSET_NAME)

    # Download binary asset.
    model_data, content_type = github_get(
        asset_url,
        token,
        "application/octet-stream",
    )

    if "application/json" in content_type.lower():
        raise RuntimeError(
            "GitHub returned JSON instead of the model binary."
        )

    # Verify integrity before writing the file.
    actual_hash = calculate_sha256(model_data)

    if actual_hash != EXPECTED_SHA256:
        raise RuntimeError(
            "MODEL CHECKSUM MISMATCH!\n"
            f"Expected: {EXPECTED_SHA256}\n"
            f"Received: {actual_hash}\n"
            "The downloaded model will NOT be saved."
        )

    MODEL_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temporary_path = MODEL_PATH.with_name(
        MODEL_PATH.name + ".download"
    )

    try:
        temporary_path.write_bytes(model_data)
        os.replace(temporary_path, MODEL_PATH)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()

    print("SHA-256 verification: PASSED")
    print("Model saved:", MODEL_PATH)
    print("Size:", len(model_data), "bytes")
    print("=" * 60)
    print("MODEL DOWNLOAD SUCCESSFUL")


if __name__ == "__main__":
    try:
        download_model()

    except Exception as error:
        print("\nMODEL DOWNLOAD FAILED:", error)
        sys.exit(1)