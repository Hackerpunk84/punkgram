"""Credits: @hackerpunk2019 — PhD Curzi Fernando L.

Build channel↔user / channel↔channel link graphs and export a self-contained
HTML viewer (offline-friendly, open in any browser).
"""
from __future__ import annotations

import html
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from modules.report_guide import confidence_of


def _nid(*parts: Any) -> str:
    raw = ":".join(str(p) for p in parts if p is not None and str(p) != "")
    return raw.replace(" ", "_")[:120] or "node"


def _label_user(p: dict) -> str:
    if p.get("username"):
        return f"@{p['username']}"
    name = f"{p.get('first_name') or ''} {p.get('last_name') or ''}".strip()
    if name:
        return name[:28]
    return f"id:{p.get('id')}"


def _label_channel(ch: dict) -> str:
    if ch.get("username"):
        return f"@{ch['username']}"
    return (ch.get("title") or str(ch.get("id") or "channel"))[:36]


def empty_graph(title: str = "PunkGram graph") -> dict:
    return {
        "title": title,
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "nodes": [],
        "edges": [],
        "legend": [],
        "howto": "",
        "stats": {},
    }


def _add_node(nodes: dict, nid: str, *, label: str, kind: str, meta: dict | None = None):
    if nid in nodes:
        # merge meta lightly
        if meta:
            nodes[nid]["meta"].update({k: v for k, v in meta.items() if v is not None})
        return
    nodes[nid] = {
        "id": nid,
        "label": label,
        "kind": kind,  # seed | channel | user | bot | pivot
        "meta": meta or {},
    }


def _add_edge(edges: list, src: str, dst: str, *, relation: str, note: str = ""):
    if not src or not dst or src == dst:
        return
    edges.append({"from": src, "to": dst, "relation": relation, "note": note or relation})


def graph_from_people_hunt(report: dict) -> dict:
    ch = report.get("channel") or {}
    seed_id = _nid("ch", ch.get("id") or report.get("queried_target") or "seed")
    nodes: dict[str, dict] = {}
    edges: list[dict] = []

    _add_node(
        nodes,
        seed_id,
        label=_label_channel(ch) if ch else str(report.get("queried_target")),
        kind="seed",
        meta={
            "title": ch.get("title"),
            "id": ch.get("id"),
            "username": ch.get("username"),
            "broadcast": ch.get("broadcast"),
            "megagroup": ch.get("megagroup"),
        },
    )

    for p in report.get("people") or []:
        pid = _nid("u", p.get("id") or p.get("username") or _label_user(p))
        kind = "bot" if p.get("is_bot") or p.get("role") == "bot" else "user"
        conf = confidence_of(p)
        _add_node(
            nodes,
            pid,
            label=_label_user(p),
            kind=kind,
            meta={
                "id": p.get("id"),
                "username": p.get("username"),
                "role": p.get("role"),
                "membership": p.get("membership"),
                "confidence": conf,
                "sources": p.get("sources") or ([p.get("source")] if p.get("source") else []),
            },
        )
        sources = p.get("sources") or ([p.get("source")] if p.get("source") else ["linked"])
        rel = str(sources[0] or "linked")
        _add_edge(edges, seed_id, pid, relation=rel, note=",".join(str(s) for s in sources[:4]))

    fwd = report.get("forwards") or {}
    for c in fwd.get("channels") or []:
        cid = _nid("ch", c.get("id") or c.get("username") or c.get("title"))
        _add_node(
            nodes,
            cid,
            label=_label_channel(c),
            kind="channel",
            meta={"id": c.get("id"), "username": c.get("username"), "title": c.get("title")},
        )
        _add_edge(edges, seed_id, cid, relation="forward_from", note="forward source channel")

    for g in (report.get("homonym_replies") or {}).get("homonym_groups") or []:
        gid = _nid("ch", g.get("id") or g.get("username") or g.get("title"))
        _add_node(
            nodes,
            gid,
            label=_label_channel(g),
            kind="channel",
            meta={"id": g.get("id"), "username": g.get("username"), "title": g.get("title")},
        )
        _add_edge(edges, seed_id, gid, relation="homonym", note="similar title / discussion")

    return _finalize(
        nodes,
        edges,
        title=f"People-hunt — {_label_channel(ch) if ch else report.get('queried_target')}",
        howto_key="people",
    )


def graph_from_channel_intel(report: dict) -> dict:
    ch = report.get("channel") or {}
    seed_id = _nid("ch", ch.get("id") or report.get("queried_target") or "seed")
    nodes: dict[str, dict] = {}
    edges: list[dict] = []

    _add_node(
        nodes,
        seed_id,
        label=_label_channel(ch) if ch else str(report.get("queried_target")),
        kind="seed",
        meta={
            "title": ch.get("title"),
            "id": ch.get("id"),
            "username": ch.get("username"),
            "about": (ch.get("about") or "")[:200],
        },
    )

    linked = report.get("linked_discussion")
    if linked and linked.get("id"):
        lid = _nid("ch", linked.get("id"))
        _add_node(
            nodes,
            lid,
            label=_label_channel(linked),
            kind="channel",
            meta={
                "id": linked.get("id"),
                "username": linked.get("username"),
                "title": linked.get("title"),
                "megagroup": linked.get("megagroup"),
            },
        )
        _add_edge(edges, seed_id, lid, relation="linked_discussion")
        for m in (linked.get("members") or [])[:40]:
            uid = _nid("u", m.get("id") or m.get("username"))
            kind = "bot" if m.get("is_bot") else "user"
            _add_node(
                nodes,
                uid,
                label=_label_user(m),
                kind=kind,
                meta={"id": m.get("id"), "username": m.get("username"), "role": m.get("role")},
            )
            _add_edge(edges, lid, uid, relation="linked_member", note=str(m.get("role") or "member"))

    for piv in report.get("resolved_pivots") or report.get("about_pivots") or []:
        val = piv.get("value") or piv.get("username") or piv.get("kind")
        resolved = piv.get("resolved") or {}
        if resolved.get("type") == "User" and resolved.get("id"):
            uid = _nid("u", resolved["id"])
            _add_node(
                nodes,
                uid,
                label=f"@{resolved.get('username')}" if resolved.get("username") else str(resolved["id"]),
                kind="bot" if resolved.get("bot") else "user",
                meta={"id": resolved.get("id"), "username": resolved.get("username")},
            )
            _add_edge(edges, seed_id, uid, relation=str(piv.get("kind") or "pivot"), note=str(val))
        elif resolved.get("id"):
            cid = _nid("ch", resolved["id"])
            _add_node(
                nodes,
                cid,
                label=resolved.get("title") or str(resolved["id"]),
                kind="channel",
                meta={"id": resolved.get("id"), "username": resolved.get("username")},
            )
            _add_edge(edges, seed_id, cid, relation=str(piv.get("kind") or "pivot"), note=str(val))
        else:
            pid = _nid("piv", piv.get("kind"), val)
            _add_node(nodes, pid, label=str(val)[:36], kind="pivot", meta={"kind": piv.get("kind"), "value": val})
            _add_edge(edges, seed_id, pid, relation="unresolved_pivot")

    for r in report.get("related_dialogs") or []:
        rid = _nid("ch", r.get("id") or r.get("username") or r.get("title"))
        _add_node(
            nodes,
            rid,
            label=_label_channel(r),
            kind="channel",
            meta={"id": r.get("id"), "username": r.get("username"), "title": r.get("title")},
        )
        _add_edge(edges, seed_id, rid, relation="related_dialog")

    return _finalize(
        nodes,
        edges,
        title=f"Channel-intel — {_label_channel(ch) if ch else report.get('queried_target')}",
        howto_key="intel",
    )


def graph_from_watch_hunt(report: dict) -> dict:
    nodes: dict[str, dict] = {}
    edges: list[dict] = []
    for w in report.get("watched") or []:
        uid = _nid("u", w.get("user_id") or w.get("username"))
        _add_node(
            nodes,
            uid,
            label=f"@{w['username']}" if w.get("username") else str(w.get("user_id")),
            kind="user",
            meta={"id": w.get("user_id"), "username": w.get("username"), "labels": w.get("labels")},
        )
    for h in report.get("hits") or []:
        uid = _nid("u", h.get("user_id") or h.get("username"))
        if uid not in nodes:
            _add_node(
                nodes,
                uid,
                label=f"@{h['username']}" if h.get("username") else str(h.get("user_id")),
                kind="user",
                meta={"id": h.get("user_id"), "username": h.get("username")},
            )
        cref = h.get("channel_ref") or h.get("ref") or h.get("channel_id")
        cid = _nid("ch", cref)
        _add_node(nodes, cid, label=str(cref)[:36], kind="channel", meta={"ref": cref})
        _add_edge(
            edges,
            uid,
            cid,
            relation=str(h.get("method") or "sighting"),
            note=str(h.get("match") or h.get("note") or ""),
        )
    return _finalize(nodes, edges, title="Watchlist hunt — ricomparse", howto_key="watch")


def graph_from_chain(report: dict) -> dict:
    nodes: dict[str, dict] = {}
    edges: list[dict] = []
    for entry in report.get("entries") or []:
        t = entry.get("target") or "?"
        ch = (entry.get("intel") or {}).get("channel") or {}
        seed_id = _nid("ch", ch.get("id") or t)
        _add_node(
            nodes,
            seed_id,
            label=_label_channel(ch) if ch.get("id") else str(t),
            kind="seed",
            meta={"target": t, "id": ch.get("id"), "title": ch.get("title")},
        )
        for p in entry.get("people") or []:
            pid = _nid("u", p.get("id") or p.get("username") or _label_user(p))
            kind = "bot" if p.get("is_bot") or p.get("role") == "bot" else "user"
            _add_node(
                nodes,
                pid,
                label=_label_user(p),
                kind=kind,
                meta={
                    "id": p.get("id"),
                    "username": p.get("username"),
                    "role": p.get("role"),
                    "membership": p.get("membership"),
                    "confidence": confidence_of(p),
                    "sources": p.get("sources") or [],
                },
            )
            srcs = p.get("sources") or ([p.get("source")] if p.get("source") else ["people_hunt"])
            _add_edge(edges, seed_id, pid, relation=str(srcs[0]), note=",".join(str(s) for s in srcs[:4]))
        for m in entry.get("members") or []:
            if m.get("is_bot"):
                continue
            if m.get("role") not in ("creator", "admin") and not m.get("username"):
                continue
            pid = _nid("u", m.get("id") or m.get("username"))
            _add_node(
                nodes,
                pid,
                label=_label_user(m),
                kind="user",
                meta={"id": m.get("id"), "username": m.get("username"), "role": m.get("role")},
            )
            _add_edge(edges, seed_id, pid, relation=str(m.get("role") or "member"))
        linked = (entry.get("intel") or {}).get("linked")
        if linked and linked.get("id"):
            lid = _nid("ch", linked["id"])
            _add_node(nodes, lid, label=_label_channel(linked), kind="channel", meta=dict(linked))
            _add_edge(edges, seed_id, lid, relation="linked_discussion")
        for piv in (entry.get("intel") or {}).get("pivots") or []:
            res = piv.get("resolved") or {}
            if res.get("type") == "User" and res.get("id"):
                uid = _nid("u", res["id"])
                _add_node(
                    nodes,
                    uid,
                    label=f"@{res.get('username')}" if res.get("username") else str(res["id"]),
                    kind="bot" if res.get("bot") else "user",
                    meta={"id": res.get("id"), "username": res.get("username")},
                )
                _add_edge(edges, seed_id, uid, relation=str(piv.get("kind") or "pivot"))

    return _finalize(nodes, edges, title="OSINT chain — overview", howto_key="chain")


def graph_from_report(report: dict) -> dict | None:
    """Auto-detect report type and build a graph, or None if not graphable."""
    if not isinstance(report, dict):
        return None
    if report.get("entries") is not None and report.get("dossiers") is not None:
        return graph_from_chain(report)
    if report.get("people") is not None and (
        report.get("api_status") is not None or report.get("invite_peek") is not None
    ):
        return graph_from_people_hunt(report)
    if report.get("resolved_pivots") is not None or report.get("about_pivots") is not None:
        return graph_from_channel_intel(report)
    if report.get("hits") is not None and report.get("watched") is not None:
        return graph_from_watch_hunt(report)
    return None


def _finalize(nodes: dict, edges: list, *, title: str, howto_key: str) -> dict:
    import i18n

    node_list = list(nodes.values())
    # dedupe edges
    seen = set()
    uniq_edges = []
    for e in edges:
        key = (e["from"], e["to"], e["relation"])
        if key in seen:
            continue
        seen.add(key)
        uniq_edges.append(e)

    stats = {
        "nodes": len(node_list),
        "edges": len(uniq_edges),
        "users": sum(1 for n in node_list if n["kind"] == "user"),
        "bots": sum(1 for n in node_list if n["kind"] == "bot"),
        "channels": sum(1 for n in node_list if n["kind"] in ("channel", "seed")),
    }
    legend = [
        {"kind": "seed", "label": i18n.t("graph_kind_seed"), "color": "#e11d48"},
        {"kind": "channel", "label": i18n.t("graph_kind_channel"), "color": "#2563eb"},
        {"kind": "user", "label": i18n.t("graph_kind_user"), "color": "#16a34a"},
        {"kind": "bot", "label": i18n.t("graph_kind_bot"), "color": "#ca8a04"},
        {"kind": "pivot", "label": i18n.t("graph_kind_pivot"), "color": "#9333ea"},
    ]
    return {
        "title": title,
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "nodes": node_list,
        "edges": uniq_edges,
        "legend": legend,
        "howto": i18n.t(f"howto_{howto_key}"),
        "howto_next": i18n.t(f"howto_{howto_key}_next"),
        "stats": stats,
    }


def export_graph_html(graph: dict, path: str | Path) -> Path:
    """Write a self-contained interactive HTML graph (no CDN required)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data_json = json.dumps(graph, ensure_ascii=False, default=str)
    title = html.escape(str(graph.get("title") or "PunkGram graph"))
    howto = html.escape(str(graph.get("howto") or ""))
    howto_next = html.escape(str(graph.get("howto_next") or ""))
    stats = graph.get("stats") or {}

    page = f"""<!DOCTYPE html>
<html lang="it">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{title}</title>
<style>
:root {{
  --bg:#0f1419; --panel:#1a2332; --text:#e7ecf3; --muted:#93a4b8;
  --accent:#38bdf8; --line:#334155;
}}
* {{ box-sizing:border-box; }}
body {{
  margin:0; font-family: ui-sans-serif, system-ui, Segoe UI, Roboto, sans-serif;
  background: radial-gradient(1200px 600px at 10% -10%, #1e3a5f 0%, var(--bg) 55%);
  color: var(--text); min-height:100vh;
}}
header {{
  padding:1.1rem 1.4rem; border-bottom:1px solid var(--line);
  background:rgba(15,20,25,.85); backdrop-filter:blur(8px);
  position:sticky; top:0; z-index:5;
}}
h1 {{ margin:0 0 .35rem; font-size:1.25rem; letter-spacing:.02em; }}
.sub {{ color:var(--muted); font-size:.92rem; line-height:1.45; max-width:90ch; }}
.next {{ margin-top:.55rem; color:var(--accent); font-weight:600; }}
.layout {{ display:grid; grid-template-columns: 1fr 320px; gap:0; height:calc(100vh - 120px); }}
@media (max-width:900px) {{ .layout {{ grid-template-columns:1fr; height:auto; }} }}
#canvas-wrap {{ position:relative; background:#0b1220; border-right:1px solid var(--line); min-height:520px; }}
canvas {{ width:100%; height:100%; display:block; cursor:grab; }}
aside {{ padding:1rem; overflow:auto; background:var(--panel); }}
.stat {{ display:flex; gap:.6rem; flex-wrap:wrap; margin:.8rem 0 1rem; }}
.pill {{
  background:#0f172a; border:1px solid var(--line); border-radius:999px;
  padding:.25rem .7rem; font-size:.8rem; color:var(--muted);
}}
.legend {{ list-style:none; padding:0; margin:0 0 1rem; }}
.legend li {{ display:flex; align-items:center; gap:.55rem; margin:.35rem 0; font-size:.9rem; }}
.dot {{ width:12px; height:12px; border-radius:50%; display:inline-block; }}
#detail {{
  background:#0f172a; border:1px solid var(--line); border-radius:12px;
  padding:.85rem; min-height:140px; font-size:.88rem; color:var(--muted);
  white-space:pre-wrap; word-break:break-word;
}}
.hint {{ font-size:.8rem; color:var(--muted); margin-top:1rem; line-height:1.4; }}
.toolbar {{ display:flex; gap:.5rem; flex-wrap:wrap; margin-top:.7rem; }}
button {{
  background:#0ea5e9; color:#04111a; border:0; border-radius:8px;
  padding:.4rem .75rem; font-weight:700; cursor:pointer;
}}
button.secondary {{ background:#1e293b; color:var(--text); border:1px solid var(--line); }}
</style>
</head>
<body>
<header>
  <h1>{title}</h1>
  <div class="sub">{howto}</div>
  <div class="next">→ {howto_next}</div>
  <div class="toolbar">
    <button type="button" onclick="resetView()">Reset vista</button>
    <button type="button" class="secondary" onclick="downloadJson()">Scarica JSON grafo</button>
  </div>
</header>
<div class="layout">
  <div id="canvas-wrap"><canvas id="g"></canvas></div>
  <aside>
    <div class="stat">
      <span class="pill">nodi: {stats.get("nodes", 0)}</span>
      <span class="pill">link: {stats.get("edges", 0)}</span>
      <span class="pill">user: {stats.get("users", 0)}</span>
      <span class="pill">canali: {stats.get("channels", 0)}</span>
      <span class="pill">bot: {stats.get("bots", 0)}</span>
    </div>
    <strong>Legenda</strong>
    <ul class="legend" id="legend"></ul>
    <strong>Dettaglio nodo</strong>
    <div id="detail">Clicca un nodo nel grafo per vedere ID, @, fonti e significato del collegamento.</div>
    <p class="hint">
      Pallino rosso = canale di partenza. Verde = utente. Blu = altro canale.
      Un collegamento non prova sempre l’appartenenza: guarda la confidenza e la fonte.
      File generato da PunkGram — HackerPunk Lab. Uso autorizzato only.
    </p>
  </aside>
</div>
<script>
const GRAPH = {data_json};
const COLORS = {{
  seed:"#e11d48", channel:"#2563eb", user:"#16a34a", bot:"#ca8a04", pivot:"#9333ea"
}};
const canvas = document.getElementById('g');
const ctx = canvas.getContext('2d');
const detail = document.getElementById('detail');
const legend = document.getElementById('legend');
(GRAPH.legend||[]).forEach(l => {{
  const li = document.createElement('li');
  li.innerHTML = '<span class="dot" style="background:'+l.color+'"></span>'+l.label;
  legend.appendChild(li);
}});

let nodes = (GRAPH.nodes||[]).map((n,i) => ({{
  ...n,
  x: Math.cos(i)*180 + 400,
  y: Math.sin(i)*180 + 300,
  vx:0, vy:0, r: n.kind==='seed' ? 16 : 11
}}));
const edges = GRAPH.edges||[];
const byId = Object.fromEntries(nodes.map(n => [n.id, n]));

function resize() {{
  const wrap = document.getElementById('canvas-wrap');
  const dpr = window.devicePixelRatio || 1;
  canvas.width = wrap.clientWidth * dpr;
  canvas.height = wrap.clientHeight * dpr;
  canvas.style.width = wrap.clientWidth+'px';
  canvas.style.height = wrap.clientHeight+'px';
  ctx.setTransform(dpr,0,0,dpr,0,0);
}}
window.addEventListener('resize', resize); resize();

let scale = 1, ox = 0, oy = 0, dragging=null, panning=false, lastX=0, lastY=0;

canvas.addEventListener('mousedown', e => {{
  const p = screenToWorld(e.offsetX, e.offsetY);
  const hit = nodes.find(n => (n.x-p.x)**2 + (n.y-p.y)**2 < (n.r+4)**2);
  if (hit) {{ dragging = hit; showDetail(hit); }}
  else {{ panning = true; lastX=e.offsetX; lastY=e.offsetY; }}
}});
window.addEventListener('mouseup', () => {{ dragging=null; panning=false; }});
canvas.addEventListener('mousemove', e => {{
  if (dragging) {{
    const p = screenToWorld(e.offsetX, e.offsetY);
    dragging.x = p.x; dragging.y = p.y; dragging.vx=0; dragging.vy=0;
  }} else if (panning) {{
    ox += (e.offsetX-lastX); oy += (e.offsetY-lastY);
    lastX=e.offsetX; lastY=e.offsetY;
  }}
}});
canvas.addEventListener('wheel', e => {{
  e.preventDefault();
  const factor = e.deltaY < 0 ? 1.08 : 0.92;
  scale = Math.min(3, Math.max(0.35, scale*factor));
}}, {{passive:false}});

function screenToWorld(x,y) {{
  return {{ x:(x-ox)/scale, y:(y-oy)/scale }};
}}
function showDetail(n) {{
  const m = n.meta||{{}};
  const lines = [
    'Tipo: '+n.kind,
    'Etichetta: '+n.label,
    m.id != null ? 'ID: '+m.id : null,
    m.username ? '@'+m.username : null,
    m.role ? 'Ruolo: '+m.role : null,
    m.membership ? 'Nel canale: '+m.membership : null,
    m.confidence ? 'Confidenza: '+m.confidence : null,
    m.sources ? 'Fonti: '+(Array.isArray(m.sources)?m.sources.join(', '):m.sources) : null,
    m.title ? 'Titolo: '+m.title : null,
    m.about ? 'About: '+m.about : null,
  ].filter(Boolean);
  const linked = edges.filter(e => e.from===n.id || e.to===n.id).slice(0,12)
    .map(e => (e.from===n.id?'→ ':'← ')+e.relation+(e.note?(' · '+e.note):''));
  detail.textContent = lines.join('\\n') + (linked.length?('\\n\\nCollegamenti:\\n'+linked.join('\\n')):'');
}}

function step() {{
  // simple force layout
  for (let i=0;i<nodes.length;i++) {{
    for (let j=i+1;j<nodes.length;j++) {{
      const a=nodes[i], b=nodes[j];
      let dx=a.x-b.x, dy=a.y-b.y;
      let d2 = dx*dx+dy*dy || 0.01;
      let d = Math.sqrt(d2);
      let f = 900/(d2);
      dx/=d; dy/=d;
      a.vx += dx*f; a.vy += dy*f;
      b.vx -= dx*f; b.vy -= dy*f;
    }}
  }}
  edges.forEach(e => {{
    const a=byId[e.from], b=byId[e.to]; if(!a||!b) return;
    let dx=b.x-a.x, dy=b.y-a.y;
    a.vx += dx*0.01; a.vy += dy*0.01;
    b.vx -= dx*0.01; b.vy -= dy*0.01;
  }});
  const cx=400, cy=300;
  nodes.forEach(n => {{
    n.vx += (cx-n.x)*0.002;
    n.vy += (cy-n.y)*0.002;
    n.vx *= 0.85; n.vy *= 0.85;
    if (n !== dragging) {{ n.x += n.vx; n.y += n.vy; }}
  }});
}}

function draw() {{
  const w = canvas.clientWidth, h = canvas.clientHeight;
  ctx.clearRect(0,0,w,h);
  ctx.save();
  ctx.translate(ox, oy); ctx.scale(scale, scale);
  edges.forEach(e => {{
    const a=byId[e.from], b=byId[e.to]; if(!a||!b) return;
    ctx.beginPath(); ctx.moveTo(a.x,a.y); ctx.lineTo(b.x,b.y);
    ctx.strokeStyle = 'rgba(148,163,184,.45)'; ctx.lineWidth = 1.2; ctx.stroke();
    const mx=(a.x+b.x)/2, my=(a.y+b.y)/2;
    ctx.fillStyle = 'rgba(148,163,184,.75)'; ctx.font = '10px sans-serif';
    ctx.fillText(String(e.relation||'').slice(0,18), mx+4, my-4);
  }});
  nodes.forEach(n => {{
    ctx.beginPath(); ctx.arc(n.x,n.y,n.r,0,Math.PI*2);
    ctx.fillStyle = COLORS[n.kind] || '#94a3b8'; ctx.fill();
    ctx.lineWidth = 2; ctx.strokeStyle = '#0f172a'; ctx.stroke();
    ctx.fillStyle = '#e2e8f0'; ctx.font = '12px sans-serif';
    ctx.fillText(String(n.label||'').slice(0,22), n.x+n.r+4, n.y+4);
  }});
  ctx.restore();
}}

function loop() {{ step(); draw(); requestAnimationFrame(loop); }}
function resetView() {{ scale=1; ox=0; oy=0; }}
function downloadJson() {{
  const blob = new Blob([JSON.stringify(GRAPH,null,2)], {{type:'application/json'}});
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob);
  a.download = 'punkgram_graph.json'; a.click();
}}
loop();
</script>
</body>
</html>
"""
    path.write_text(page, encoding="utf-8")
    # also dump raw graph json next to html
    path.with_suffix(".graph.json").write_text(
        json.dumps(graph, indent=2, ensure_ascii=False, default=str), encoding="utf-8"
    )
    return path


def maybe_export_graph(report: dict, json_path: str | Path) -> Path | None:
    """If report is graphable, write sibling .html next to the JSON path."""
    graph = graph_from_report(report)
    if not graph or not graph.get("nodes"):
        return None
    json_path = Path(json_path)
    html_path = json_path.with_suffix(".html")
    # Prefer clear name: foo.json → foo_graph.html if suffix conflict with other html
    if html_path.exists() and html_path.suffix == ".html":
        html_path = json_path.with_name(json_path.stem + "_graph.html")
    return export_graph_html(graph, html_path)
