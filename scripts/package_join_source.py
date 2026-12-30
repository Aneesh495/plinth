"""Deterministic isolated native signed join source archive (no compiler binary)."""
import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "LICENSE",
    "docs/JOIN_REPLAY_SOURCE.md",
    "src/main/frege/org/plinth/diff/ZSet.fr",
    "src/main/frege/org/plinth/diff/JoinReplayCLI.fr",
    "src/test/frege/org/plinth/test/NativeZSetControls.fr",
    "scripts/verify_join_replay.py",
    "scripts/verify_join_source.py",
    "scripts/package_join_source.py",
)


def main():
    data = {name: (ROOT / name).read_bytes() for name in FILES}
    manifest = {name: hashlib.sha256(value).hexdigest() for name, value in data.items()}
    data["MANIFEST.json"] = (json.dumps(manifest, sort_keys=True, indent=2) + "\n").encode()
    with tarfile.open(sys.argv[1], "w", format=tarfile.USTAR_FORMAT) as archive:
        for name, value in sorted(data.items()):
            member = tarfile.TarInfo(name)
            member.size = len(value)
            member.mode = 0o644
            member.mtime = member.uid = member.gid = 0
            archive.addfile(member, io.BytesIO(value))
    print("Source tar SHA256:", hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
