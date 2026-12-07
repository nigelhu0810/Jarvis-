from app.memory.vault import load_documents, get_vault_path

def main():

    print(f"Vault location: {get_vault_path()}")

    documents = load_documents()

    print(f"Loaded {len(documents)} documents.\n")

    for document in documents:
        print(f"Title: {document.title}")
        print(f"Path: {document.path}")
        print(f"Characters: {len(document.content)}\n")
        print("-" * 40)

    jarvis_note = next(
        (
            document for document in documents
            if document.path == "Projects/JARVIS.md"
        ),
        None
    )

    if jarvis_note:
        print("\nJARVIS note found preview")
        print(jarvis_note.content[:500])

if __name__ == "__main__":
    main()