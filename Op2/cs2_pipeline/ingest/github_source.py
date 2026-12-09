# Tiedostojen haku Valven GitHub-reposta

import requests

from cs2_pipeline import config

HEADERS = {"User-Agent": "cs2-dataputki (school project)"}


def list_folder(folder: str) -> list[str]:
    """Kansion tiedostojen nimet GitHubin API:sta"""
    response = requests.get(
        f"{config.GITHUB_API_URL}/{folder}",
        headers=HEADERS,
        timeout=config.REQUEST_TIMEOUT_SECONDS,
    )
    if response.status_code == 404:
        return []
    response.raise_for_status()
    return [item["name"] for item in response.json() if item["type"] == "file"]


def download_text(path: str) -> str | None:
    """Lataa tiedoston tai ottaa sen välimuistista jos se on jo haettu"""
    cache_file = config.RAW_CACHE_DIR / path
    if cache_file.exists():
        return cache_file.read_text(encoding="utf-8")

    response = requests.get(
        f"{config.GITHUB_RAW_URL}/{path}",
        headers=HEADERS,
        timeout=config.REQUEST_TIMEOUT_SECONDS,
    )
    if response.status_code == 404:
        return None
    response.raise_for_status()

    cache_file.parent.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(response.text, encoding="utf-8")
    return response.text
