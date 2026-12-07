from dataclasses import dataclass
from pathlib import Path

from app.config import settings, ROOT_DIR

@dataclass(frozen=True)
class VaultDocument:
    path: str
    title: str
    content: str

def get_vault_path() -> Path:

    path = settings.vault_path

    if not path.is_absolute():
        path = ROOT_DIR / path

    path = path.resolve()

    if not path.is_dir():
        raise FileNotFoundError(f"Obsidian Vault path does not exist: {path}")

    return path

def load_documents() -> list[VaultDocument]:

    vault = get_vault_path()

    documents: list[VaultDocument] = []

    for file in sorted(vault.rglob("*.md")):

        relative_path = file.relative_to(vault)

        # Ignore hidden files and directories
        if any(
            part.startswith(".")
            for part in relative_path.parts
        ):
            continue

        # Avoid reading files outside the vault
        if file.is_symlink():
            continue

        if not file.resolve().is_relative_to(vault):
            continue

        content = file.read_text(
            encoding="utf-8"
        )

        documents.append(
            VaultDocument(
                path=relative_path.as_posix(),
                title=file.stem,
                content=content
            )
        )

    return documents