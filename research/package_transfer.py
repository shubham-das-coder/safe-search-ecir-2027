"""Create a shareable code and derived results archive. Excludes raw or local inputs."""

from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from .common import Path, digest
from .transfer_study import validate


def package():
    for i in [18, 19, 20]:
        validate(i)
    files = [
        Path(p)
        for p in [
            "README.md",
            "LICENSE",
            "assets.json",
            "config.yaml",
            "requirements.txt",
            "test_transfer.py",
            "test_paper.py",
            "test_research.py",
            "test_extensions.py",
            "history_contrasts.csv",
            "analyze_history.py",
            "paper/TRANSFER.md",
            "paper/PROTOCOL.md",
            "paper/RESULTS.md",
            "paper/STUDY.md",
            "paper/review.html",
        ]
    ]
    files += list(Path("research").glob("*.py"))
    for d in ["figures", "tables", "exp18", "exp19", "exp20"]:
        files.extend(
            p
            for p in (Path("paper") / d).iterdir()
            if p.is_file()
            and p.suffix in [".csv", ".pdf", ".png", ".tex", ".md", ".json"]
        )
    files = sorted(set(files))
    dest = Path("results/transfer_18_20.zip")
    tmp = dest.with_suffix(".tmp")
    with ZipFile(tmp, "w") as z:
        for p in files:
            name = p.as_posix()
            assert name.startswith(("paper/", "research/")) or len(p.parts) == 1
            z.writestr(ZipInfo(name), p.read_bytes(), compress_type=ZIP_DEFLATED)
        z.writestr(
            ZipInfo("SHA256SUMS"),
            "".join(f"{digest(p)}  {p.as_posix()}\n" for p in files),
        )
    with ZipFile(tmp) as z:
        assert z.testzip() is None
        for f in files:
            assert z.read(f.as_posix()) == f.read_bytes()
    tmp.replace(dest)
    print(dest, len(files), "files", digest(dest))


if __name__ == "__main__":
    package()
