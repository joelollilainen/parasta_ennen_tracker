"""Entry point for production servers.

Unlike local development, production must not fall back to a temporary secret
key or a database that disappears on the next deployment. A missing variable
stops the app from starting.
"""

import os

from parasta_ennen import create_app

app = create_app(
    {
        "SECRET_KEY": os.environ["SECRET_KEY"],
        "DATABASE": os.environ["DATABASE_PATH"],
    }
)
