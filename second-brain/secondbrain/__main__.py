"""python -m secondbrain  -> starts the local web app."""
import os

from .web import create_app


def main():
    port = int(os.environ.get("PORT", "5000"))
    app = create_app(auto_seed=os.environ.get("SECOND_BRAIN_NO_SEED") != "1")
    print(f"Second Brain running at http://127.0.0.1:{port}  (AI: {app.config['PROVIDER'].name}, DB: {app.config['DB'].path})")
    app.run(host="127.0.0.1", port=port, debug=False)


if __name__ == "__main__":
    main()
