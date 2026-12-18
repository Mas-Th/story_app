from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
for folder in sorted(ROOT.glob("[01][0-9]_*")):
    sys.path.insert(0, str(folder))
AGENT = ROOT.parent / "07_tai_lieu_va_quy_trinh_agent"
sys.path.insert(0, str(AGENT))
