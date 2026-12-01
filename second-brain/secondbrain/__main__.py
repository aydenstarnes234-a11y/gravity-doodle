"""python -m secondbrain                 -> run the app in this terminal
python -m secondbrain open            -> start it in the background if needed and open the dashboard (the `ayden` command)
python -m secondbrain stop            -> stop the background app
python -m secondbrain reset-password  -> clear the password (data is kept); you'll set a new one on next visit
"""
import os
import sys


def main():
    args = sys.argv[1:]
    if args == ["open"]:
        from .launcher import open_dashboard
        sys.exit(open_dashboard())
    if args == ["stop"]:
        from .launcher import stop
        sys.exit(stop())
    if args == ["reset-password"]:
        from . import auth
        from .db import DB
        db = DB()
        auth.reset_password(db)
        print(f"Password cleared for {db.path}. Open the app to set a new one.")
        return
    if args:
        print(__doc__)
        sys.exit(2)

    from .web import create_app
    port = int(os.environ.get("PORT", "5000"))
    app = create_app(auto_seed=os.environ.get("SECOND_BRAIN_NO_SEED") != "1")
    print(f"Second Brain (AI: {app.config['PROVIDER'].name}, DB: {app.config['DB'].path})")
    print(f"  Dashboard:     http://127.0.0.1:{port}/        (React build: cd web && npm install && npm run build)")
    print(f"  Classic pages: http://127.0.0.1:{port}/classic")
    app.run(host="127.0.0.1", port=port, debug=False)


if __name__ == "__main__":
    main()
