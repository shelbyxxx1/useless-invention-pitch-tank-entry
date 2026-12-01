import os
from pathlib import Path


PITCH = (
    "Invest in the Spill Notary: a coaster that traces water rings in permanent ink, "
    "because we believe temporary damage is a missed opportunity."
)


def main() -> None:
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "entry.txt").write_text(PITCH, encoding="utf-8")


if __name__ == "__main__":
    main()
