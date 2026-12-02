"""
app.py — Flask application factory for the FrankySense game API.

Defines create_app(), which builds and configures the Flask application.
Gunicorn is invoked as:

    gunicorn --workers 1 --threads 8 'app:create_app()'

The factory pattern means the app object is not created at import time,
so test code (and gunicorn) can call create_app() on demand rather than
relying on a module-level side effect.

Requirements addressed: 9.1, 11.1
"""

import os

from flask import Flask, send_from_directory
from werkzeug.middleware.proxy_fix import ProxyFix

from routes import game


# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------

def create_app() -> Flask:
    """
    Build and return a configured Flask application.

    Called by gunicorn at startup (`gunicorn 'app:create_app()'`) and by
    pytest-flask fixtures.  Nothing here accesses the database or the
    AI_Service — that happens lazily when the first request arrives.
    """

    # static_folder=None tells Flask not to auto-serve a /static/ directory.
    # In production we register our own static-file routes below so we control
    # exactly which paths serve files; in development the React dev server
    # handles all static assets independently.
    app = Flask(__name__, static_folder=None)

    # -----------------------------------------------------------------------
    # ProxyFix — real visitor IP for rate limiting
    # -----------------------------------------------------------------------
    # When Flask runs behind a reverse proxy (nginx, gunicorn, AWS ALB), the
    # proxy sets an X-Forwarded-For header containing the original client IP
    # and fills request.remote_addr with its own IP instead.  Without this
    # middleware, rate_limiter.py would see the proxy IP for every request,
    # effectively sharing the per-IP budget across all visitors.
    #
    # ProxyFix(app, x_for=1) tells Werkzeug to trust exactly one forwarding
    # hop: it reads the leftmost IP from X-Forwarded-For and writes it back
    # into request.remote_addr, so rate_limiter.check_and_consume(ip) always
    # receives the real visitor IP (Requirement 14.1).
    #
    # x_for=1 (not a larger number) means we trust only one proxy layer.
    # Trusting more hops than we actually have would let a malicious client
    # spoof its IP by injecting extra X-Forwarded-For values.
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1)

    # -----------------------------------------------------------------------
    # Blueprint registration
    # -----------------------------------------------------------------------
    # The "game" blueprint owns all /sessions routes.  Registering it here
    # keeps app.py clean and lets routes.py be tested in isolation by giving
    # pytest a fresh app object via create_app().
    app.register_blueprint(game)

    # -----------------------------------------------------------------------
    # CORS — development only
    # -----------------------------------------------------------------------
    # In production, Flask serves the React build from the same origin
    # (see the static-file section below), so no CORS headers are needed —
    # the browser never makes a cross-origin request.
    #
    # In local development the React dev server runs on a different port
    # (e.g. http://localhost:5173), so the browser would block fetch() calls
    # to the Flask server (e.g. http://localhost:5000) without an explicit
    # Access-Control-Allow-Origin header.
    #
    # Setting DEV_ORIGIN in the shell (or in .env) enables CORS for that
    # specific origin only.  Leaving it unset in production means no CORS
    # headers are added, which is the correct posture when both tiers share
    # one URL.
    dev_origin = os.environ.get("DEV_ORIGIN", "")

    if dev_origin:
        # An after_request hook runs after every view function and lets us
        # attach headers to the response before it is sent to the client.
        # We attach it only when DEV_ORIGIN is set so the production binary
        # contains no CORS logic at all.
        @app.after_request
        def add_cors_headers(response):
            """
            Add CORS headers for the local React dev server.

            Three headers are needed:
            - Access-Control-Allow-Origin: tells the browser which origin
              may read the response.  We use the specific origin rather than
              "*" so credentialled requests would also work if added later.
            - Access-Control-Allow-Headers: needed for preflight (OPTIONS)
              requests because fetch() sends Content-Type when the body is
              JSON.
            - Access-Control-Allow-Methods: tells the browser which HTTP
              methods are permitted from the allowed origin; GET is included
              so OPTIONS preflight responses don't puzzle the browser.
            """
            response.headers["Access-Control-Allow-Origin"] = dev_origin
            response.headers["Access-Control-Allow-Headers"] = "Content-Type"
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
            return response

    else:
        # -----------------------------------------------------------------------
        # Production static-file serving
        # -----------------------------------------------------------------------
        # When DEV_ORIGIN is not set we are in production mode.  Flask serves
        # the React build directly so the whole game is reachable from a single
        # URL with no CORS overhead.
        #
        # The React build is expected at backend/static/ (next to this file).
        # The build step is: `npm run build:prod` inside frontend/, which runs
        # `vite build` and copies frontend/dist/ to backend/static/.
        #
        # Two routes are needed:
        #
        #   /assets/<path>  — Vite puts hashed JS/CSS bundles in dist/assets/;
        #                     these are served verbatim (long cache lifetimes
        #                     are safe because Vite fingerprints the filenames).
        #
        #   /               — Everything else (including deep React Router paths
        #                     if any are added later) returns index.html so the
        #                     SPA's client-side router can take over.  This
        #                     catch-all is registered last so the /sessions API
        #                     routes registered by the blueprint above take
        #                     precedence for /sessions/... paths.

        import os as _os
        # Resolve the dist directory relative to this file's location so the
        # app works regardless of the current working directory.
        # The build output is copied into backend/static/ by
        # `npm run build:prod` (frontend/scripts/copy-dist.mjs).
        _dist_dir = _os.path.join(_os.path.dirname(__file__), "static")
        _dist_dir = _os.path.abspath(_dist_dir)

        @app.route("/assets/<path:filename>")
        def serve_asset(filename):
            """
            Serve Vite-generated static assets (JS, CSS, images) from
            frontend/dist/assets/.

            send_from_directory validates that `filename` does not escape the
            directory (path traversal protection) and sets the correct
            Content-Type header automatically.
            """
            return send_from_directory(
                _os.path.join(_dist_dir, "assets"),
                filename,
            )

        @app.route("/", defaults={"path": ""})
        @app.route("/<path:path>")
        def serve_index(path):
            """
            Catch-all route: return React's index.html for every request that
            is not matched by the API blueprint or the /assets/ route above.

            This lets React Router handle client-side navigation without 404s
            when the user refreshes a deep URL.  The API routes registered by
            the blueprint always win over this catch-all because Flask matches
            routes in registration order and the blueprint was registered
            before this function.
            """
            return send_from_directory(_dist_dir, "index.html")

    return app
