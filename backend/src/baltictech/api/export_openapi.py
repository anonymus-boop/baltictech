"""Write the API's OpenAPI schema to a file. The dashboard generates its TypeScript types from it.

Run with:  python -m baltictech.api.export_openapi ../web/src/lib/api/openapi.json
CI runs this too and fails if the committed file is out of date.
"""

import json
import sys
from pathlib import Path

from baltictech.api.main import app


def main() -> None:
    schema = json.dumps(app.openapi(), indent=2, sort_keys=True, ensure_ascii=False)
    # newline="\n": identical bytes on Windows and on CI's Linux, so the drift check is stable.
    Path(sys.argv[1]).write_text(schema + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
