"""Create an original still in inbox using the same scene art as the film."""

import argparse
import json
import re
import subprocess
import tempfile

from resources import INBOX, ROOT


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("--three", action="store_true")
    parser.add_argument("--phase", type=float, default=0.5)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", args.name) or not 0 <= args.phase <= 1:
        parser.error("Use a simple ID and phase 0..1")
    target = INBOX / (args.name + ".png")
    if target.exists():
        parser.error("Choose a new ID to preserve the existing original")
    with tempfile.TemporaryDirectory(dir=INBOX) as folder:
        temp = INBOX / folder / "plate.png"
        props = json.dumps({"three": args.three, "phase": args.phase})
        subprocess.run(
            [
                "node",
                "node_modules/@remotion/cli/remotion-cli.js",
                "still",
                "src/index.ts",
                "Plate",
                str(temp),
                "--props=" + props,
                "--gl=swangle",
            ],
            cwd=ROOT.parent / "02_frontend_remotion",
            check=True,
        )
        target.hardlink_to(temp)
    print(target)


if __name__ == "__main__":
    main()
