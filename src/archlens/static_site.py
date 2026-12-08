"""Export report bundles as a static website (``archlens view report.archlens --static site/``).

The dashboard is copied as is; every request its read-only views make is answered now and saved under
``api/`` (the frontend's static mode reads those files instead of calling a server). The result can be
hosted anywhere that serves files, GitHub Pages included, at any sub-path.
"""

from __future__ import annotations

import base64
import html
import inspect
import itertools
import json
import re
import shutil
from pathlib import Path
from typing import Any

from fastapi import Response
from fastapi.routing import APIRoute

from archlens.server import WEB_DIST, AppState, ExportRequest, _enclosing_span, create_app

LEVELS, THEMES, FONTS, DIRECTIONS = ("macro", "module", "op"), ("neurips_pastel", "okabe_ito", "grayscale"), \
    ("sans", "serif"), ("TB", "LR")


class StaticExportError(RuntimeError):
    pass


def _routes(state: AppState) -> dict[tuple[str, str], Any]:
    app = create_app(state, allowed_hosts=None)  # endpoints are called directly, not over HTTP
    return {(m, r.path): r.endpoint for r in app.routes if isinstance(r, APIRoute) for m in r.methods}


def _plain(data: Any) -> Any:
    """An endpoint's return value as JSON-able data (endpoints may return a ready Response)."""
    if isinstance(data, Response):
        return json.loads(bytes(data.body))
    return data.model_dump(mode="json") if hasattr(data, "model_dump") else data


def _write(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, Response):
        data = bytes(data.body)
    if isinstance(data, bytes | str):
        path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
    else:
        path.write_text(json.dumps(data, default=str), encoding="utf-8")


def _locations(x: Any, out: set[tuple[str, int]]) -> None:
    if isinstance(x, dict):
        if isinstance(x.get("file"), str) and isinstance(x.get("line"), int) and x["line"] >= 1:
            out.add((x["file"], x["line"]))
        for v in x.values():
            _locations(v, out)
    elif isinstance(x, list):
        for v in x:
            _locations(v, out)


def safe_name(s: str) -> str:
    """File name for a source path / hardware key (mirrored in frontend/src/static.ts)."""
    return re.sub(r"[^A-Za-z0-9._-]", "_", s)


def _human(n: float | None) -> str | None:
    if not n:
        return None
    for div, unit in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if n >= div:
            return f"{n / div:.3g}{unit}"
    return f"{n:g}"


def _preview_card(name: str, facts: list[str], figure_svg: str | None) -> str:
    """A 1200x627 link-preview card (Open Graph size): model name, key numbers, the macro figure."""
    fig = ""
    if figure_svg:
        unitless = re.sub(r'(width|height)="([0-9.]+)pt"', r'\1="\2"', figure_svg, count=2)
        data = base64.b64encode(unitless.encode("utf-8")).decode("ascii")
        fig = (f'<rect x="40" y="200" width="1120" height="387" rx="14" fill="#fff" stroke="#e2e6ee"/>'
               f'<image x="60" y="215" width="1080" height="357" preserveAspectRatio="xMidYMid meet" '
               f'href="data:image/svg+xml;base64,{data}"/>')
    line = html.escape("  ·  ".join(facts))
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="627" viewBox="0 0 1200 627" '
        'font-family="Helvetica, Arial, \'Liberation Sans\', sans-serif">'
        '<rect width="1200" height="627" fill="#f5f7fb"/>'
        '<text x="48" y="78" font-size="26" fill="#4f46e5" font-weight="700">ArchLens report</text>'
        f'<text x="48" y="132" font-size="46" fill="#111827" font-weight="700">{html.escape(name)}</text>'
        f'<text x="48" y="176" font-size="24" fill="#4b5563">{line}</text>'
        f"{fig}</svg>"
    )


def _png(svg: str) -> bytes | None:
    try:
        import resvg_py
    except ImportError:  # optional extra: archlens-ml[png]
        return None
    return bytes(resvg_py.svg_to_bytes(svg_string=svg, background="white"))


def _head_tags(title: str, description: str, image: str | None, url: str | None) -> str:
    e = html.escape
    tags = [f'<meta name="description" content="{e(description)}">',
            '<meta property="og:type" content="website">',
            f'<meta property="og:title" content="{e(title)}">',
            f'<meta property="og:description" content="{e(description)}">',
            '<meta name="twitter:card" content="summary_large_image">']
    if url:
        tags.append(f'<meta property="og:url" content="{e(url)}">')
    if image:
        tags += [f'<meta property="og:image" content="{e(image)}">',
                 '<meta property="og:image:width" content="1200">',
                 '<meta property="og:image:height" content="627">']
    return "\n    ".join(tags)


def _call(fn: Any, **kw: Any) -> Any:
    accepted = inspect.signature(fn).parameters
    return fn(**{k: v for k, v in kw.items() if k in accepted})


def export_static(state: AppState, out: Path, figures: bool = True, site_url: str | None = None) -> list[str]:
    """Write the static site for every project in ``state`` (read-only bundles) to ``out``.

    ``site_url`` (where the site will be hosted) makes the link-preview image URL absolute, which
    LinkedIn, Slack and X need to show it.
    """
    if not (WEB_DIST / "index.html").is_file():
        raise StaticExportError("the dashboard bundle (web_dist/) is missing: build the frontend first")
    out = Path(out)
    if out.exists() and any(out.iterdir()):
        if not (out / "api" / "meta.json").is_file():
            raise StaticExportError(f"{out} is not empty and is not an earlier static export; refusing to overwrite")
        shutil.rmtree(out)
    shutil.copytree(WEB_DIST, out)
    index = (out / "index.html").read_text(encoding="utf-8")
    index = re.sub(r'(src|href)="/assets/', r'\1="./assets/', index)  # serve from any sub-path
    index = index.replace("<head>", "<head>\n    <script>window.__ARCHLENS_STATIC__ = true;</script>", 1)
    (out / "index.html").write_text(index, encoding="utf-8")

    r = _routes(state)
    api = out / "api"
    meta = _plain(r[("GET", "/api/meta")]())
    meta["static"] = True
    for p in meta["projects"]:
        p["root"] = None  # local paths stay local
    _write(api / "meta.json", meta)
    notes: list[str] = []
    for proj in state.projects.values():
        pid = proj.id
        d = api / "projects" / pid
        ir_json = _plain(r[("GET", "/api/projects/{pid}/ir")](pid=pid))
        _write(d / "ir.json", ir_json)
        _write(d / "layout-overrides.json", _call(r[("GET", "/api/projects/{pid}/layout-overrides")], pid=pid))
        _write(d / "git.json", {"is_repo": False})  # a report's sources are not a checkout
        for kind in ("weights", "profile"):
            _write(d / "results" / f"{kind}.json", _call(r[("GET", "/api/projects/{pid}/results/{kind}")],
                                                         pid=pid, kind=kind))
        _write(d / "edit" / "history.json", [])

        # click-to-source: every location the IR points at, with its enclosing function / class span
        locs: set[tuple[str, int]] = set()
        _locations(ir_json, locs)
        by_file: dict[str, set[int]] = {}
        for f, line in locs:
            by_file.setdefault(f, set()).add(line)
        for f, lines in sorted(by_file.items()):
            src = proj.root / f
            if not src.is_file() or proj.root.resolve() not in src.resolve().parents:
                continue
            text = src.read_text(encoding="utf-8-sig", errors="replace")
            n = len(text.splitlines())
            spans = {str(ln): [s, min(e, n)] for ln in sorted(lines) for s, e in [_enclosing_span(text, ln)]}
            _write(d / "files" / f"{safe_name(f)}.json", {"lines": text.splitlines(), "spans": spans})

        # roofline: every hardware preset at the traced batch size
        roof = r[("GET", "/api/projects/{pid}/roofline")]
        try:
            default = _plain(_call(roof, pid=pid, hardware=None, batch=None, precision="half"))
            _write(d / "roofline" / "default.json", default)
            for hw in default.get("hardware_options", {}):
                _write(d / "roofline" / f"{safe_name(hw)}.json",
                       _call(roof, pid=pid, hardware=hw, batch=None, precision="half"))
        except Exception as e:  # noqa: BLE001 - no Tier 2: the panel explains that itself
            notes.append(f"{pid}: no roofline ({e})")

        # Paper Studio previews
        if figures:
            exp = r[("POST", "/api/projects/{pid}/export")]
            for level, theme, font, direction, shapes in itertools.product(LEVELS, THEMES, FONTS, DIRECTIONS,
                                                                           (False, True)):
                req = ExportRequest(level=level, theme=theme, font=font, direction=direction, show_shapes=shapes)
                key = "-".join([level, theme, font, direction, "0", "1" if shapes else "0"])
                _write(d / "export" / f"{key}.svg", exp(pid=pid, req=req).body)

    _link_preview(state, out, r, notes, site_url)
    return notes


def _link_preview(state: AppState, out: Path, r: dict, notes: list[str], site_url: str | None) -> None:
    """Title, description and a preview image, so a shared link to the report isn't blank."""
    proj = next(iter(state.projects.values()), None)
    if proj is None:
        return
    ir = _plain(r[("GET", "/api/projects/{pid}/ir")](pid=proj.id))
    mm = ir.get("model_meta") or {}
    name = mm.get("class_name") or proj.name
    facts = [f"{p} parameters" for p in [_human(mm.get("total_params"))] if p]
    facts += [f"{f} FLOPs" for f in [_human(mm.get("total_flops"))] if f]
    facts.append("Tiers " + "+".join(map(str, ir.get("active_tiers") or [1])))
    title = f"{name} · ArchLens report"
    description = (f"Interactive architecture of {name} ({', '.join(facts)}): graph, click-to-source, "
                   "lints, roofline and figures. Made with ArchLens.")
    fig = out / "api" / "projects" / proj.id / "export" / "macro-neurips_pastel-sans-LR-0-0.svg"
    png = _png(_preview_card(name, facts, fig.read_text(encoding="utf-8") if fig.is_file() else None))
    image = None
    if png is None:
        notes.append("no link-preview image (install the optional renderer: pipx inject archlens-ml resvg-py)")
    else:
        (out / "preview.png").write_bytes(png)
        image = (site_url.rstrip("/") + "/preview.png") if site_url else "preview.png"
        if not site_url:
            notes.append("pass --site-url so link previews can find the image (they need an absolute URL)")
    index_path = out / "index.html"
    index = index_path.read_text(encoding="utf-8")
    index = re.sub(r"<title>.*?</title>", f"<title>{html.escape(title)}</title>", index, count=1, flags=re.S)
    index = index.replace("</head>", "    " + _head_tags(title, description, image,
                                                       site_url.rstrip("/") + "/" if site_url else None)
                          + "\n  </head>", 1)
    index_path.write_text(index, encoding="utf-8")
