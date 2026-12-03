"""Credits: @hackerpunk2019 — PhD Curzi Fernando L.

Local Flask UI for PunkGram — bind 127.0.0.1 only by default.
"""
from __future__ import annotations

import json
from pathlib import Path

from flask import Flask, jsonify, render_template, request, abort

ROOT = Path(__file__).resolve().parents[1]


def create_app() -> Flask:
    app = Flask(
        __name__,
        template_folder=str(Path(__file__).parent / "templates"),
        static_folder=str(Path(__file__).parent / "static"),
    )
    app.config["JSON_AS_ASCII"] = False

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/cases")
    def cases_page():
        return render_template("cases.html")

    @app.get("/jobs/<job_id>")
    def job_page(job_id: str):
        return render_template("job.html", job_id=job_id)

    # --- API -----------------------------------------------------------------

    @app.get("/api/health")
    def api_health():
        import ui
        from client import session_storage_bytes

        try:
            storage = session_storage_bytes()
        except Exception as e:
            storage = {"error": str(e)}
        return jsonify(
            {
                "ok": True,
                "tool": ui.TOOL_NAME,
                "version": ui.TOOL_VERSION,
                "session_storage": storage,
            }
        )

    @app.get("/api/packs")
    def api_packs():
        from modules.cybercrime import pack_names, list_packs_by_category

        return jsonify(
            {"packs": pack_names(), "by_category": list_packs_by_category()}
        )

    @app.get("/api/cases")
    def api_cases():
        cases_root = ROOT / "output" / "cases"
        rows = []
        if cases_root.is_dir():
            for d in sorted(cases_root.iterdir(), reverse=True):
                if not d.is_dir():
                    continue
                man = d / "manifest.json"
                meta = {}
                if man.exists():
                    try:
                        meta = json.loads(man.read_text(encoding="utf-8"))
                    except Exception:
                        meta = {}
                rows.append(
                    {
                        "slug": d.name,
                        "path": str(d),
                        "target": meta.get("target") or meta.get("pack"),
                        "kind": meta.get("kind"),
                        "created_at": meta.get("created_at"),
                        "has_dossier": (d / "dossier.md").exists(),
                        "has_graph": any(d.glob("*graph*.html"))
                        or (d / "chain_report.html").exists(),
                    }
                )
        return jsonify({"cases": rows[:80]})

    @app.post("/api/session/reclaim")
    def api_reclaim():
        from client import reclaim_session_storage, session_storage_bytes

        stats = reclaim_session_storage(compact=True, verbose=False)
        return jsonify({"ok": True, "stats": stats, "storage": session_storage_bytes()})

    @app.get("/api/jobs")
    def api_jobs():
        from web.jobs import list_jobs

        return jsonify({"jobs": list_jobs()})

    @app.get("/api/jobs/<job_id>")
    def api_job(job_id: str):
        from web.jobs import get_job

        job = get_job(job_id)
        if not job:
            abort(404)
        return jsonify(job)

    @app.post("/api/run/<kind>")
    def api_run(kind: str):
        from modules.input_gate import InputRejected, require_pack, require_target, require_int
        from web import jobs as jobmod

        data = request.get_json(silent=True) or {}
        kind = (kind or "").strip().lower()

        try:
            if kind == "profile":
                target = require_target(data.get("target"))
                params = {"target": target, "join_invite": bool(data.get("join_invite"))}

                async def _work(client):
                    from modules.profile import lookup_target

                    return await lookup_target(
                        client, params["target"], join_invite=params["join_invite"]
                    )

                def runner(params, log):
                    log(f"profile {params['target']}")

                    async def inner(client):
                        return await _work(client)

                    return jobmod.run_telethon(inner)

            elif kind == "people-hunt":
                target = require_target(data.get("target"))
                limit = require_int(data.get("limit", 80), field="limit", minimum=10, maximum=300)
                params = {
                    "target": target,
                    "limit": limit,
                    "alphabet": bool(data.get("alphabet", False)),
                    "advanced": bool(data.get("advanced", False)),
                }

                def runner(params, log):
                    log(f"people-hunt {params['target']}")

                    async def inner(client):
                        from modules.people_hunt import gather_people_hunt

                        rep = await gather_people_hunt(
                            client,
                            params["target"],
                            message_limit=params["limit"],
                            alphabet=params["alphabet"],
                            enrich=False,
                            advanced=params["advanced"],
                        )
                        people = rep.get("people") or []
                        return {
                            "people_count": len(people),
                            "api_status": rep.get("api_status"),
                            "notes": (rep.get("notes") or [])[:8],
                            "sample": [
                                {
                                    "id": p.get("id"),
                                    "username": p.get("username"),
                                    "role": p.get("role"),
                                    "sources": p.get("sources"),
                                }
                                for p in people[:25]
                            ],
                        }

                    return jobmod.run_telethon(inner)

            elif kind == "channel-intel":
                target = require_target(data.get("target"))
                params = {"target": target}

                def runner(params, log):
                    log(f"channel-intel {params['target']}")

                    async def inner(client):
                        from modules.channel_intel import gather_channel_intel

                        rep = await gather_channel_intel(
                            client, params["target"], message_limit=60, linked_member_limit=40
                        )
                        return {
                            "channel": rep.get("channel"),
                            "linked": bool(rep.get("linked_discussion")),
                            "pivots": len(rep.get("pivots") or []),
                            "notes": (rep.get("notes") or [])[:6],
                        }

                    return jobmod.run_telethon(inner)

            elif kind == "cybercrime":
                pack = require_pack(data.get("pack") or "hacktivism")
                max_q = require_int(
                    data.get("max_queries", 4), field="max_queries", minimum=1, maximum=20
                )
                params = {
                    "pack": pack,
                    "max_queries": max_q,
                    "deep": bool(data.get("deep", False)),
                }

                def runner(params, log):
                    log(f"cybercrime pack={params['pack']}")

                    async def inner(client):
                        from modules.cybercrime import discover_cybercrime

                        rep = await discover_cybercrime(
                            client,
                            pack=params["pack"],
                            max_queries=params["max_queries"],
                            fingerprint=False,
                            use_global=True,
                            use_posts=False,
                            use_hashtag=True,
                            use_web=True,
                            use_about=False,
                            deep=params["deep"],
                        )
                        return {
                            "pack": params["pack"],
                            "channels": len(rep.get("channels") or []),
                            "noise": rep.get("filtered_noise"),
                            "sample": [
                                {
                                    "id": c.get("id"),
                                    "title": c.get("title"),
                                    "username": c.get("username"),
                                    "monoforum": c.get("monoforum"),
                                    "enumerable": c.get("enumerable"),
                                }
                                for c in (rep.get("channels") or [])[:20]
                            ],
                        }

                    return jobmod.run_telethon(inner)

            elif kind == "members":
                target = require_target(data.get("target"))
                max_m = require_int(
                    data.get("max_members", 40), field="max_members", minimum=1, maximum=500
                )
                params = {"target": target, "max_members": max_m}

                def runner(params, log):
                    log(f"members {params['target']}")

                    async def inner(client):
                        from modules.members import scrape_members

                        rows = await scrape_members(
                            client, params["target"], max_members=params["max_members"]
                        )
                        return {
                            "count": len(rows),
                            "sample": [
                                {
                                    "id": r.get("id"),
                                    "username": r.get("username"),
                                    "role": r.get("role"),
                                }
                                for r in rows[:30]
                            ],
                        }

                    return jobmod.run_telethon(inner)

            elif kind == "validate-target":
                target = require_target(data.get("target"))
                return jsonify({"ok": True, "target": target})

            else:
                return jsonify({"ok": False, "error": f"Unknown kind: {kind}"}), 400

        except InputRejected as e:
            return jsonify({"ok": False, "error": str(e), "blocked": True}), 400

        job = jobmod.enqueue(kind, params, runner)
        return jsonify({"ok": True, "job": job})

    return app


def main(host: str = "127.0.0.1", port: int = 8787, debug: bool = False) -> None:
    app = create_app()
    print(f"PunkGram web UI → http://{host}:{port}/  (lab local only)")
    if host not in ("127.0.0.1", "localhost", "::1"):
        print("WARNING: binding beyond localhost — ensure lab firewall allows it.")
    if debug:
        app.run(host=host, port=port, debug=True)
    else:
        from waitress import serve

        serve(app, host=host, port=port, threads=4)
