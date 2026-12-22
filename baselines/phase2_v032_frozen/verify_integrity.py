import json
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent

manifest = json.loads(
    (ROOT / "integrity_manifest.json").read_text(
        encoding="utf-8"
    )
)

def sha256(path):

    digest = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(block)

    return digest.hexdigest()

failures = []

expected_files = set()

for artifact in manifest["artifacts"]:

    relative_path = artifact["file"]

    expected_files.add(relative_path)

    path = ROOT / relative_path

    if not path.is_file():

        failures.append(
            (relative_path, "MISSING")
        )

        continue

    if path.stat().st_size != artifact["size_bytes"]:

        failures.append(
            (relative_path, "SIZE_MISMATCH")
        )

        continue

    if sha256(path) != artifact["sha256"]:

        failures.append(
            (relative_path, "HASH_MISMATCH")
        )

actual_files = {

    str(path.relative_to(ROOT)).replace("\\", "/")

    for path in ROOT.rglob("*")

    if path.is_file()

    and "__pycache__" not in path.parts

    and path.suffix not in {".pyc", ".pyo"}

    and path != ROOT / "integrity_manifest.json"
}

for extra in sorted(actual_files - expected_files):

    failures.append((extra, "UNEXPECTED_FILE"))

assert len(expected_files) == manifest["artifact_count"]

if failures:

    for failure in failures:

        print("FAIL:", failure)

    raise SystemExit(1)

print(
    "INTEGRITY VERIFIED:",
    len(expected_files),
    "/",
    manifest["artifact_count"]
)

print("Unexpected files: 0")
print("Modified files: 0")
