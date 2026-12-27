"""Generate extera-plugins.json for the exteraGram plugin catalog."""

from __future__ import annotations

import ast
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "extera-plugins.json"
PLUGINS_DIR = ROOT / "plugins"

REPOSITORY = {
    "schema": 1,
    "name": "lyydhy Plugins",
    "description": "Public exteraGram plugins by lyydhy.",
    "author": "lyydhy",
    "homepage": "https://github.com/lyydhy/exteragram-plugins",
}


def read_metadata(path: Path) -> dict[str, object]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    metadata: dict[str, object] = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if not isinstance(target, ast.Name) or not target.id.startswith("__"):
            continue
        try:
            metadata[target.id.strip("_")] = ast.literal_eval(node.value)
        except (TypeError, ValueError):
            continue
    return metadata


def normalize_list(value: object) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [part.strip() for part in value.split(",") if part.strip()]
    if isinstance(value, (list, tuple)):
        return [str(item) for item in value]
    return [str(value)]


def plugin_entry(path: Path) -> dict[str, object]:
    metadata = read_metadata(path)
    data = path.read_bytes()
    relative_path = path.relative_to(ROOT).as_posix()
    updated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "id": metadata["id"],
        "name": metadata["name"],
        "description": metadata.get("description", ""),
        "version": metadata["version"],
        "author": metadata.get("author", ""),
        "icon": metadata.get("icon", ""),
        "app_version": metadata.get("app_version", ""),
        "sdk_version": metadata.get("sdk_version", ""),
        "requirements": normalize_list(metadata.get("requirements")),
        "category": metadata.get("category", "misc"),
        "updated_at": updated_at,
        "file": relative_path,
        "sha256": hashlib.sha256(data).hexdigest(),
        "size": len(data),
    }


def main() -> None:
    plugins = []
    for path in sorted(PLUGINS_DIR.rglob("*")):
        if path.is_file() and path.suffix in {".plugin", ".elyx"}:
            plugins.append(plugin_entry(path))

    ids = [entry["id"] for entry in plugins]
    duplicates = sorted({item for item in ids if ids.count(item) > 1})
    if duplicates:
        raise SystemExit(f"duplicate plugin ids: {', '.join(duplicates)}")

    index = {**REPOSITORY, "plugins": plugins}
    INDEX.write_text(
        json.dumps(index, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"{INDEX.name}: {len(plugins)} plugins")


if __name__ == "__main__":
    main()
