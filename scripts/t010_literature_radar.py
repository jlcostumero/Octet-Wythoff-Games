#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
t010_literature_radar.py — Exhaustive VPN Literature Radar (CrossRef + arXiv + OpenAlex)
for OP-2026-10: Step-Bounded Odd-Pile Diagonal Nim, Moore's Nim, and Invariant Games.
"""
from __future__ import annotations

import json
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PROXY = "http://127.0.0.1:8888"
UA = "OctetPascalResearch/1.0 (mailto:octet-pascal@zenodo.org)"

opener = urllib.request.build_opener(
    urllib.request.ProxyHandler({"http": PROXY, "https": PROXY})
)
opener.addheaders = [("User-Agent", UA)]


def get_json(url: str, timeout: int = 25):
    with opener.open(url, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_text(url: str, timeout: int = 25) -> str:
    with opener.open(url, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


CROSSREF_QUERIES = [
    "Moore generalization game called nim 1910",
    "Jenkyns Mayberry Nimk game 1980",
    "Boros Gurvich Ho Makino slow Nim Moore",
    "Golomb mathematical investigation games take-away 1966",
    "Duchene Rigo invariant games",
    "Larsson star-operator invariant subtraction games",
    "Larsson aperiodic subtraction game nim-dimension two",
    "Gurvich Vyalyi multidimensional subtraction games",
    "Duchene Gravier geometrical extensions Wythoff",
    "Duchene Fraenkel Nowakowski Rigo preserving P positions",
    "Ho two variants Wythoff preserving P positions",
    "Liu Li restricted version Wythoff game",
    "Weinstein invariance Sprague-Grundy variants Wythoff",
    "Li Wu self-similarity P-positions 2n+1 dimensional Wythoff",
    "Fraenkel heap games numeration systems sequences 1998",
    "Sun Zeilberger Fraenkel N-heap Wythoff conjectures",
    "Fraenkel Zusman new heap game",
    "Blass Fraenkel Sprague-Grundy function Wythoff game 1990",
    "Bouton Nim game complete mathematical theory 1901",
    "Guy Smith G-values of various games 1956",
    "bounded diagonal subtraction Nim piles heaps",
    "subtraction Nim diagonal move equal number all piles",
]

ARXIV_QUERIES = [
    'all:"Moore" AND all:"Nim"',
    'all:"slow Nim" OR all:"Moore\'s Nim"',
    'all:"invariant game" OR all:"invariant subtraction"',
    'all:"preserving" AND all:"positions" AND (all:"Nim" OR all:"Wythoff")',
    'all:"subtraction game" AND (all:"multidimensional" OR all:"heaps" OR all:"piles")',
    'all:"diagonal" AND (all:"subtraction game" OR all:"bounded" OR all:"Nim")',
]

OPENALEX_QUERIES = [
    "step-bounded diagonal Nim",
    "bounded Moore Nim subtraction",
    "invariant subtraction game P-positions Nim",
    "multidimensional subtraction game diagonal equal tokens all heaps",
    "preserving P-positions subtraction Nim",
]


def main() -> int:
    out_dir = Path(__file__).resolve().parents[1] / "kb"
    out_dir.mkdir(parents=True, exist_ok=True)
    report = {"crossref": {}, "arxiv": {}, "openalex": {}}

    print("=== 1. CROSSREF RADAR ===")
    for q in CROSSREF_QUERIES:
        time.sleep(0.25)
        url = (
            "https://api.crossref.org/works?query="
            + urllib.parse.quote(q)
            + "&rows=5&select=DOI,title,author,issued,container-title,abstract"
        )
        try:
            items = get_json(url)["message"]["items"]
            hits = []
            print(f"\n[CR] {q}:")
            for it in items:
                yr = (it.get("issued", {}).get("date-parts", [[None]])[0][0])
                aus = [f"{a.get('given','')} {a.get('family','')}".strip() for a in it.get("author", [])[:5]]
                ti = " ".join((it.get("title") or [""])[0].split())
                ct = (it.get("container-title") or [""])[0]
                ab = " ".join((it.get("abstract") or "").split())[:350]
                hits.append({"doi": it.get("DOI"), "year": yr, "authors": aus, "title": ti, "journal": ct, "abstract": ab})
                print(f"  - {it.get('DOI')} ({yr}) [{', '.join(aus)}]: {ti[:90]} ({ct})")
            report["crossref"][q] = hits
        except Exception as e:
            print(f"  ! Error on '{q}': {e}")

    print("\n=== 2. ARXIV RADAR ===")
    ns = {"a": "http://www.w3.org/2005/Atom"}
    for q in ARXIV_QUERIES:
        time.sleep(0.35)
        url = "https://export.arxiv.org/api/query?search_query=" + urllib.parse.quote(q) + "&max_results=10"
        try:
            root = ET.fromstring(get_text(url))
            hits = []
            print(f"\n[arXiv] {q}:")
            for e in root.findall("a:entry", ns):
                aid = e.find("a:id", ns).text.split("/abs/")[-1]
                ti = " ".join(e.find("a:title", ns).text.split())
                aus = [a.find("a:name", ns).text for a in e.findall("a:author", ns)]
                summ = " ".join(e.find("a:summary", ns).text.split())
                hits.append({"arxiv_id": aid, "title": ti, "authors": aus, "summary": summ[:600]})
                print(f"  - [{aid}] ({', '.join(aus[:3])}): {ti}")
            report["arxiv"][q] = hits
        except Exception as e:
            print(f"  ! arXiv error on '{q}': {e}")

    print("\n=== 3. OPENALEX FULL-TEXT / ABSTRACT RADAR ===")
    for q in OPENALEX_QUERIES:
        time.sleep(0.3)
        url = "https://api.openalex.org/works?search=" + urllib.parse.quote(q) + "&per-page=8"
        try:
            res = get_json(url).get("results", [])
            hits = []
            print(f"\n[OA] {q}:")
            for w in res:
                doi = (w.get("doi") or "").replace("https://doi.org/", "")
                yr = w.get("publication_year")
                ti = w.get("title") or ""
                aus = [a.get("author", {}).get("display_name", "") for a in w.get("authorships", [])[:4]]
                hits.append({"doi": doi, "year": yr, "title": ti, "authors": aus})
                print(f"  - {doi} ({yr}) [{', '.join(aus)}]: {ti[:95]}")
            report["openalex"][q] = hits
        except Exception as e:
            print(f"  ! OpenAlex error on '{q}': {e}")

    (out_dir / "raw_literature_radar.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print("\nSaved full radar dump to kb/raw_literature_radar.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
