"""Servidor de desenvolvimento: python -m painel (em produção, gunicorn painel.app:server)."""
import os

from painel.app import app

app.run(host=os.environ.get("PAINEL_HOST", "127.0.0.1"), port=int(os.environ.get("PAINEL_PORTA", "8050")),
        debug=os.environ.get("PAINEL_DEBUG") == "1")
