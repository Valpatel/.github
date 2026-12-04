"""Render the GitHub organization masthead using the pinned project's diagram and type."""
import argparse
import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape, quoteattr

import heroes  # .gen/tools/hero, checked out by the profile and check workflows

ROOT = Path(__file__).resolve().parents[1]
SVG = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG)

# Graph roles correspond to the four project groups in profile/hero.json.
THEMES = {
    "light": {
        "bg": "#eeeee8", "ink": "#11120f", "muted": "#50564d", "line": "#adafa4", "panel": "#e4e6dd",
        "a1": "#3c514a", "a2": "#685014", "a3": "#4a5e39", "a4": "#4b5360",
    },
    "dark": {
        "bg": "#11120f", "ink": "#eeeee8", "muted": "#b5b9ae", "line": "#4a5047", "panel": "#20231e",
        "a1": "#a6bab0", "a2": "#d8b574", "a3": "#b7c79b", "a4": "#b3becb",
    },
}


def signature():
    """Keep the master outlines and their transforms intact in each standalone SVG."""
    master = ET.parse(ROOT / "assets/brand/valpatel-software-llc.svg").getroot()
    artwork = [node for node in master if node.tag != f"{{{SVG}}}title"]
    for node in artwork:
        node.set("fill", "var(--ink)")
    return "".join(ET.tostring(node, encoding="unicode") for node in artwork)


def render(spec, colors):
    doc = heroes.Doc()
    left = 38
    title = spec["title"]
    kicker = doc.text(spec["kicker"].upper(), "medium", 15, left, 49,
                      fill="var(--muted)", track=120)
    lines, size = heroes.wrap(doc, spec["tagline"], "medium", 28, 419, max_lines=2)
    tagline = "".join(doc.text(line, "medium", size, left, 285 + i * 36, fill="var(--ink)")
                      for i, line in enumerate(lines))
    facts = doc.text("   /   ".join(spec["facts"]).upper(), "medium", 14, left, 400,
                     fill="var(--muted)", track=60)
    diagram = heroes.motif_ops(doc, spec["motif"], (607, 27, 565, 386), mini=False, t0=0)
    css = ".in rect{fill:var(--panel);fill-opacity:1}" + "".join(doc.css)
    # Keep every project label visible from the first frame. Only diagram activity moves.
    css, diagram, _ = heroes._loop(css, diagram, doc.ambient)
    svg = (
        f'<svg xmlns="{SVG}" viewBox="0 0 1200 440" width="1200" height="440" '
        f'role="img" aria-label={quoteattr(spec["alt"])}>\n'
        f'<title>{escape(title)}</title><desc>{escape(spec["desc"])}</desc>\n'
        f'<style>{css}{heroes.REDUCED_MOTION}</style>\n'
        f'<defs>{"".join(doc.defs)}{doc.glyph_defs()}</defs>\n'
        '<rect width="1200" height="440" fill="var(--bg)"/>\n'
        '<path d="M38 67.5H568M38 366.5H568" stroke="var(--line)" fill="none"/>\n'
        f'{kicker}\n'
        f'<g id="company-wordmark" transform="translate({left} 113)">{signature()}</g>\n'
        f'{tagline}\n{facts}\n{diagram}\n</svg>\n'
    )
    return re.sub(r"var\(--(\w+)\)", lambda m: colors[m[1]], svg)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if a committed SVG is stale")
    args = parser.parse_args()
    spec, = json.loads((ROOT / "profile/hero.json").read_text())["banners"]
    for theme, colors in THEMES.items():
        path = ROOT / (spec["out"] + "-" + theme + ".svg")
        svg = render(spec, colors)
        errors = heroes.problems(svg)
        if errors:
            raise SystemExit(f"{path.name}: " + ", ".join(errors))
        if args.check:
            if not path.is_file() or path.read_text() != svg:
                raise SystemExit(f"{path.name} is stale. Run the hero renderer to regenerate it.")
        else:
            path.write_text(svg)


if __name__ == "__main__":
    main()
