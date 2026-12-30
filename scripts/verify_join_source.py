"""Verify the exact detached source tree and run its pinned native compiler."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from package_join_source import FILES

ROOT = Path(__file__).resolve().parents[1]
PINNED_BLOB = "677bcfc64bcea1f3a45fcf9effdd6c660e60d871"


def main():
    jar = Path(sys.argv[1]).resolve()
    data = jar.read_bytes()
    git_blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\x00" + data).hexdigest()
    if git_blob != PINNED_BLOB:
        raise ValueError("Frege compiler does not match the pinned Git blob")
    manifest = json.loads((ROOT / "MANIFEST.json").read_text())
    if set(manifest) != set(FILES):
        raise ValueError("Unexpected source manifest members")
    for name in FILES:
        digest = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        if digest != manifest[name]:
            raise ValueError("Source digest mismatch: " + name)
    with tempfile.TemporaryDirectory(prefix="plinth-isolated-") as temp:
        build = Path(temp)
        paths = os.pathsep.join(str(ROOT / path) for path in ("src/main/frege", "src/test/frege"))
        controls = ROOT / "src/test/frege/org/plinth/test/NativeZSetControls.fr"
        subprocess.run(["java", "-cp", str(jar), "frege.compiler.Main", "-make",
                        "-d", str(build), "-sp", paths, "-fp", str(build),
                        str(controls)], cwd=build, check=True)
        cp = os.pathsep.join([str(jar), str(build)])
        subprocess.run(["java", "-cp", cp, "org.plinth.test.NativeZSetControls"], cwd=build, check=True)
        subprocess.run([sys.executable, str(ROOT / "scripts/verify_join_replay.py"), cp],
                       cwd=build, check=True)
    print("Eight detached source files and external pinned Frege compiler verified")


if __name__ == "__main__":
    main()
