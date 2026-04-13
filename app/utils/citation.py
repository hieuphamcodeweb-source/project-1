import os


def filename_to_key(path: str) -> str:
    """Convert a PDF file path to a BibTeX citation key.

    Strips the directory prefix and file extension, then replaces spaces
    and hyphens with underscores so the result is a valid LaTeX cite key.

    Example:
        "/data/papers/attention is all you need.pdf"
        → "attention_is_all_you_need"
    """
    basename = os.path.basename(path)
    name, _ = os.path.splitext(basename)
    return name.replace(" ", "_").replace("-", "_")
