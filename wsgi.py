"""Entry point for production servers.

Unlike local development, production must not fall back to a temporary secret
key or a database that disappears on the next deployment. A missing variable or
storage folder stops the app from starting.
"""

import os
from pathlib import Path

from parasta_ennen import create_app

secret_key = os.environ["SECRET_KEY"]
database = Path(os.environ["DATABASE_PATH"])

# The app would otherwise create the folder itself, on temporary storage.
if not database.parent.is_dir():
    raise RuntimeError(
        f"{database.parent} does not exist. Is the permanent storage attached?"
    )

app = create_app({"SECRET_KEY": secret_key, "DATABASE": str(database)})
