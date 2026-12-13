#!/usr/bin/env python3
"""Zero-dependency evaluation CLI for AJIMEE-SKK.

Prediction JSONL format (one JSON object per item id):
  {"id": "ajimee_dev_business-009_w01", "candidates": ["新規", "審議", "新奇"]}
or single-best:
  {"id": "ajimee_dev_business-009_w01", "hypothesis": "新規"}

Usage:
  python3 scripts/eval_ajimee_skk.py \
      --gold data/ajimee_skk_dev.jsonl \
      --pred my_predictions.jsonl
"""

from __future__ import annotations

import argparse
import collections
import json
import unicodedata
from pathlib import Path


def normalize_width(text: str) -> str:
    """Normalize ASCII/fullwidth width variants without altering kanji/kana."""
    out = []
    for ch in text:
        code = ord(ch)
        if 0xFF01 <= code <= 0xFF5E:
            out.append(chr(code - 0xFEE0))
        elif ch == "\u3000":
            out.append(" ")
        else:
            out.append(unicodedata.normalize("NFC", ch))
    return "".join(out)


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def score_items(
    gold_rows: list[dict],
    pred_map: dict[str, list[str]],
    do_norm: bool = False,
) -> dict:
    total = len(gold_rows)
    top1 = 0
    top3 = 0
    top5 = 0
    oracle = 0
    mrr_sum = 0.0
    missing = 0

    by_phen = collections.defaultdict(lambda: [0, 0, 0, 0])  # n, top1, top3, oracle
    by_dom = collections.defaultdict(lambda: [0, 0, 0, 0])
    by_okuri = collections.defaultdict(lambda: [0, 0, 0, 0])

    for g in gold_rows:
        gid = g["id"]
        acc = g.get("acceptable") or [g["answer"]]
        if do_norm:
            acc_set = {normalize_width(a) for a in acc}
        else:
            acc_set = set(acc)

        cands = pred_map.get(gid)
        if cands is None:
            missing += 1
            cands = []

        rank = None
        for idx, c in enumerate(cands, start=1):
            key = normalize_width(c) if do_norm else c
            if key in acc_set:
                rank = idx
                break

        hit1 = 1 if rank == 1 else 0
        hit3 = 1 if (rank is not None and rank <= 3) else 0
        hit5 = 1 if (rank is not None and rank <= 5) else 0
        hit_any = 1 if rank is not None else 0
        if rank is not None:
            mrr_sum += 1.0 / rank

        top1 += hit1
        top3 += hit3
        top5 += hit5
        oracle += hit_any

        phen = g.get("phenomenon", "unknown")
        dom = g.get("domain", "general") or "general"
        ok_key = "okuri_ari" if g.get("okuri") else "okuri_nasi"
        for bucket, k in [(by_phen, phen), (by_dom, dom), (by_okuri, ok_key)]:
            bucket[k][0] += 1
            bucket[k][1] += hit1
            bucket[k][2] += hit3
            bucket[k][3] += hit_any

    def pct(x: int, n: int) -> float:
        return (100.0 * x / n) if n else 0.0

    return {
        "total": total,
        "missing": missing,
        "top1": pct(top1, total),
        "top1_in_oracle": pct(top1, oracle),
        "top3": pct(top3, total),
        "top5": pct(top5, total),
        "oracle": pct(oracle, total),
        "mrr": (mrr_sum / total) if total else 0.0,
        "by_phenomenon": {
            k: {
                "n": v[0],
                "top1": pct(v[1], v[0]),
                "top3": pct(v[2], v[0]),
                "oracle": pct(v[3], v[0]),
            }
            for k, v in sorted(by_phen.items())
        },
        "by_domain": {
            k: {
                "n": v[0],
                "top1": pct(v[1], v[0]),
                "top3": pct(v[2], v[0]),
                "oracle": pct(v[3], v[0]),
            }
            for k, v in sorted(by_dom.items())
        },
        "by_okuri": {
            k: {
                "n": v[0],
                "top1": pct(v[1], v[0]),
                "top3": pct(v[2], v[0]),
                "oracle": pct(v[3], v[0]),
            }
            for k, v in sorted(by_okuri.items())
        },
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Evaluate predictions on AJIMEE-SKK.")
    ap.add_argument("--gold", type=Path, required=True, help="Gold JSONL file (e.g. data/ajimee_skk_dev.jsonl)")
    ap.add_argument("--pred", type=Path, required=True, help="Predictions JSONL file")
    ap.add_argument("--normalize-width", action="store_true", help="Normalize fullwidth/halfwidth ASCII variants")
    ap.add_argument("--json", action="store_true", help="Output JSON instead of text summary")
    args = ap.parse_args()

    gold_rows = load_jsonl(args.gold)
    pred_rows = load_jsonl(args.pred)
    pred_map: dict[str, list[str]] = {}
    for row in pred_rows:
        rid = row["id"]
        if "candidates" in row and isinstance(row["candidates"], list):
            pred_map[rid] = [str(x) for x in row["candidates"]]
        elif "hypothesis" in row:
            pred_map[rid] = [str(row["hypothesis"])]
        else:
            pred_map[rid] = []

    res = score_items(gold_rows, pred_map, do_norm=args.normalize_width)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return

    print(f"=== AJIMEE-SKK Evaluation: {args.gold.name} (n={res['total']}, missing={res['missing']}) ===")
    print(
        f"  Top-1 : {res['top1']:.2f}%  (in-Oracle: {res['top1_in_oracle']:.2f}%)\n"
        f"  Top-3 : {res['top3']:.2f}%\n"
        f"  Top-5 : {res['top5']:.2f}%\n"
        f"  Oracle: {res['oracle']:.2f}%\n"
        f"  MRR   : {res['mrr']:.4f}"
    )
    for title, section in [
        ("By Phenomenon", res["by_phenomenon"]),
        ("By Domain", res["by_domain"]),
        ("By Okuri", res["by_okuri"]),
    ]:
        print(f"\n[{title}]")
        for k, v in section.items():
            print(
                f"  {k:<20} n={v['n']:4d}  Top-1={v['top1']:6.2f}%  Top-3={v['top3']:6.2f}%  Oracle={v['oracle']:6.2f}%"
            )


if __name__ == "__main__":
    main()
