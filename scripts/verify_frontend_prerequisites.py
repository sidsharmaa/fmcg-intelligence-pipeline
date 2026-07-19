# Frontend Prerequisites Verification
"""Verify that all docs/frontend prerequisites exist in the codebase."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REQUIRED_PATHS = [
    # Docs
    "docs/frontend/PREREQUISITES.md",
    "docs/frontend/01.md",
    "docs/frontend/02.md",
    "docs/frontend/03.md",
    "docs/frontend/04.md",
    "docs/frontend/05.md",
    "docs/frontend/06.md",
    "docs/frontend/07.md",
    "docs/frontend/08.md",
    # Frontend bootstrap
    "app/package.json",
    "app/vite.config.ts",
    "app/tsconfig.json",
    "app/tsconfig.app.json",
    "app/tailwind.config.js",
    "app/postcss.config.js",
    "app/eslint.config.js",
    "app/.prettierrc.json",
    "app/.env.example",
    "app/index.html",
    "app/src/main.tsx",
    "app/src/App.tsx",
    "app/src/vite-env.d.ts",
    # Design tokens
    "app/src/styles/tokens.css",
    "app/src/styles/globals.css",
    # Types (API contracts)
    "app/src/types/api.ts",
    "app/src/types/pipeline.ts",
    "app/src/types/deal.ts",
    "app/src/types/analytics.ts",
    "app/src/types/settings.ts",
    "app/src/types/dashboard.ts",
    "app/src/types/index.ts",
    # Mocks
    "app/src/mocks/data.ts",
    # API client
    "app/src/api/client.ts",
    "app/src/api/health.ts",
    "app/src/api/dashboard.ts",
    "app/src/api/pipeline.ts",
    "app/src/api/deals.ts",
    "app/src/api/analytics.ts",
    "app/src/api/settings.ts",
    "app/src/api/execution.ts",
    "app/src/api/index.ts",
    # Stores (Zustand)
    "app/src/store/themeStore.ts",
    "app/src/store/executionStore.ts",
    "app/src/store/notificationStore.ts",
    "app/src/store/backendStore.ts",
    "app/src/store/featureFlagStore.ts",
    # Routes / pages
    "app/src/routes/index.tsx",
    "app/src/pages/PlaceholderPage.tsx",
    # Folder structure placeholders
    "app/src/components/common/.gitkeep",
    "app/src/components/layout/.gitkeep",
    "app/src/components/dashboard/.gitkeep",
    "app/src/components/pipeline/.gitkeep",
    "app/src/components/deals/.gitkeep",
    "app/src/components/analytics/.gitkeep",
    "app/src/components/settings/.gitkeep",
    "app/src/hooks/.gitkeep",
    "app/src/layouts/.gitkeep",
    "app/src/services/.gitkeep",
    "app/src/assets/icons/.gitkeep",
    "app/src/assets/images/.gitkeep",
    "app/src/assets/logos/.gitkeep",
    "app/src/assets/illustrations/.gitkeep",
    # Backend API
    "api/__init__.py",
    "api/main.py",
    "api/schemas.py",
    "api/services.py",
]

REQUIRED_PACKAGE_DEPS = [
    "react",
    "react-dom",
    "react-router-dom",
    "@tanstack/react-query",
    "zustand",
    "axios",
    "recharts",
    "lucide-react",
    "react-hook-form",
    "zod",
    "clsx",
    "tailwind-merge",
    "sonner",
    "date-fns",
    "@tanstack/react-table",
]

REQUIRED_API_ROUTES = [
    "/api/health",
    "/api/dashboard",
    "/api/pipeline",
    "/api/pipeline/{stage}",
    "/api/deals",
    "/api/analytics",
    "/api/settings",
    "/api/execution/start",
    "/api/execution/status",
    "/api/downloads",
    "/api/download/{filename}",
    "/api/logs",
]


def check_paths() -> list[str]:
    missing = []
    for rel in REQUIRED_PATHS:
        if not (ROOT / rel).exists():
            missing.append(rel)
    return missing


def check_package_json() -> list[str]:
    import json

    pkg_path = ROOT / "app" / "package.json"
    if not pkg_path.exists():
        return ["app/package.json missing"]
    pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
    deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
    return [d for d in REQUIRED_PACKAGE_DEPS if d not in deps]


def check_api_routes() -> list[str]:
    main = (ROOT / "api" / "main.py").read_text(encoding="utf-8")
    missing = []
    for route in REQUIRED_API_ROUTES:
        # Normalize path params for source search
        needle = route.replace("{stage}", "{stage}").replace("{filename}", "{filename}")
        # Check decorator patterns
        if "/api/pipeline/{stage}" in route:
            if '@app.get("/api/pipeline/{stage}")' not in main:
                missing.append(route)
        elif "/api/download/{filename}" in route:
            if '@app.get("/api/download/{filename}")' not in main:
                missing.append(route)
        elif route == "/api/execution/start":
            if '@app.post("/api/execution/start")' not in main:
                missing.append(route)
        elif route == "/api/settings":
            if '@app.get("/api/settings")' not in main or '@app.put("/api/settings")' not in main:
                missing.append(route)
        else:
            if f'@app.get("{needle}")' not in main and f'@app.post("{needle}")' not in main:
                missing.append(route)
    return missing


def check_requirements() -> list[str]:
    req = (ROOT / "requirements.txt").read_text(encoding="utf-8").lower()
    missing = []
    for pkg in ("fastapi", "uvicorn", "pydantic"):
        if pkg not in req:
            missing.append(pkg)
    return missing


def main() -> int:
    print("Verifying frontend prerequisites...\n")
    failures = 0

    missing_paths = check_paths()
    if missing_paths:
        failures += 1
        print(f"FAIL paths ({len(missing_paths)}):")
        for p in missing_paths:
            print(f"  - {p}")
    else:
        print(f"OK  paths ({len(REQUIRED_PATHS)} required files present)")

    missing_deps = check_package_json()
    if missing_deps:
        failures += 1
        print(f"FAIL package.json deps ({len(missing_deps)}):")
        for d in missing_deps:
            print(f"  - {d}")
    else:
        print(f"OK  package.json deps ({len(REQUIRED_PACKAGE_DEPS)})")

    missing_routes = check_api_routes()
    if missing_routes:
        failures += 1
        print(f"FAIL API routes ({len(missing_routes)}):")
        for r in missing_routes:
            print(f"  - {r}")
    else:
        print(f"OK  API routes ({len(REQUIRED_API_ROUTES)})")

    missing_req = check_requirements()
    if missing_req:
        failures += 1
        print(f"FAIL requirements.txt ({len(missing_req)}):")
        for r in missing_req:
            print(f"  - {r}")
    else:
        print("OK  requirements.txt (fastapi, uvicorn, pydantic)")

    # Import API app
    sys.path.insert(0, str(ROOT))
    try:
        from api.main import app as fastapi_app

        route_paths = {getattr(r, "path", None) for r in fastapi_app.routes}
        expected = {
            "/api/health",
            "/api/dashboard",
            "/api/pipeline",
            "/api/pipeline/{stage}",
            "/api/deals",
            "/api/analytics",
            "/api/settings",
            "/api/execution/start",
            "/api/execution/status",
            "/api/downloads",
            "/api/download/{filename}",
            "/api/logs",
        }
        missing_live = sorted(expected - route_paths)
        if missing_live:
            failures += 1
            print(f"FAIL live FastAPI routes: {missing_live}")
        else:
            print(f"OK  FastAPI app imports ({fastapi_app.title})")
    except Exception as exc:
        failures += 1
        print(f"FAIL FastAPI import: {exc}")

    print()
    if failures:
        print(f"RESULT: {failures} check group(s) failed")
        return 1
    print("RESULT: all prerequisites present")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
