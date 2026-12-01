"""python -m secondbrain                 -> start the local web app
python -m secondbrain reset-password  -> clear the password (data is kept); you'll set a new one on next visit
"""
import os
import sys

from . import auth
from .db import DB
from .web import create_app


def main():
    if sys.argv[1:] == ["reset-password"]:
        db = DB()
        auth.reset_password(db)
        print(f"Password cleared for {db.path}. Open the app to set a new one.")
        return
    if sys.argv[1:]:
        print(__doc__)
        sys.exit(2)
    port = int(os.environ.get("PORT", "5000"))
    app = create_app(auto_seed=os.environ.get("SECOND_BRAIN_NO_SEED") != "1")
    print(f"Second Brain (AI: {app.config['PROVIDER'].name}, DB: {app.config['DB'].path})")
    print(f"  React dashboard: http://127.0.0.1:{port}/app/   (build it once: cd web && npm install && npm run build)")
    print(f"  Classic pages:   http://127.0.0.1:{port}/")
    app.run(host="127.0.0.1", port=port, debug=False)


if __name__ == "__main__":
    main()
