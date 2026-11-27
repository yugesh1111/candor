"""Candor agents.

Each agent returns *claims*, never free text alone. A claim names the fact it rests on and the
ledger hashes it cites. The Skeptic auditor (feature #16) then re-derives every claim from the
signed ledger and marks it verified / mismatch / uncited. An LLM may write the wording; it may
never introduce a number the ledger does not support.

LLM: set GEMINI_API_KEY to let Gemini write the wording. Without a key (or on any error) a
deterministic writer produces the same claim structure, so the demo never depends on a network.
"""
from __future__ import annotations

import json
import os

import httpx

from . import analytics

GEMINI_MODEL = os.environ.get("CANDOR_GEMINI_MODEL", "gemini-2.5-flash")


def _fmt_inr(x: float) -> str:
    return f"₹{x:,.0f}"


# ---------------------------------------------------------------- deterministic writers
def _maintenance_claims(summary: dict) -> list[dict]:
    f = summary["facts"]
    claims = [{"text": f"Machine health is {f['health_now']['value']}/100 and it is currently {f['state_now']['value']}.",
               "fact": "health_now", "value": f["health_now"]["value"], "cites": f["health_now"]["cites"]}]
    ttf = f["ttf"]["value"]
    if ttf and ttf.get("minutes"):
        lo, hi = ttf["band"]
        claims.append({"text": f"Health is falling {abs(ttf['slope_per_min'])} points/min; it crosses the alarm line in "
                               f"about {ttf['minutes']:.0f} min (likely {lo:.0f}–{hi:.0f} min). Plan a stop before then.",
                       "fact": "ttf", "value": ttf["minutes"], "cites": f["ttf"]["cites"]})
    elif ttf and ttf.get("minutes") == 0:
        claims.append({"text": "Health is already below the alarm line. Stop the machine at the next safe point.",
                       "fact": "ttf", "value": 0, "cites": f["ttf"]["cites"]})
    for p in analytics.fix_plan(summary)[:3]:
        per = " per year" if p.get("per") == "year" else ""
        claims.append({"text": f"{p['fix']}: costs {_fmt_inr(p['cost_inr'])}, avoids about {_fmt_inr(p['downtime_avoided_inr'])}"
                               f"{per} of losses (net {_fmt_inr(p['net_inr'])}).",
                       "fact": "fix_plan", "value": p["net_inr"], "key": p["fault"], "cites": p["cites"]})
    if f["idle_inr_year"]["value"]:
        claims.append({"text": f"Idling cost {_fmt_inr(f['idle_inr']['value'])} in this window — about "
                               f"{_fmt_inr(f['idle_inr_year']['value'])} a year at this rate.",
                       "fact": "idle_inr_year", "value": f["idle_inr_year"]["value"], "cites": f["idle_inr_year"]["cites"]})
    return claims


def _cbam_claims(summary: dict) -> list[dict]:
    c = analytics.cbam(summary)
    if not c:
        return []
    out = [{"text": f"Electricity used: {c['electricity_kwh']} kWh ({c['electricity_basis']}).",
            "fact": "energy_kwh", "value": c["electricity_kwh"], "cites": summary["facts"]["energy_kwh"]["cites"]},
           {"text": f"Indirect emissions: {c['indirect_emissions_kg']} kg CO2e at {c['emission_factor_kg_kwh']} kg/kWh "
                    f"({c['emission_factor_source']}).",
            "fact": "co2_kg", "value": c["indirect_emissions_kg"], "cites": summary["facts"]["co2_kg"]["cites"]}]
    if c["per_part_kg"] is not None:
        out.append({"text": f"{c['units']} × {c['product']} (CN {c['cn_code']}): {c['per_part_kg']} kg CO2e per part"
                            + (f", {c['indirect_see_t_per_t']} t CO2e per tonne of product." if c["indirect_see_t_per_t"] else "."),
                    "fact": "co2_per_part_kg", "value": c["per_part_kg"], "cites": summary["facts"]["co2_per_part_kg"]["cites"]})
    return out


# ---------------------------------------------------------------- optional LLM wording
def _llm_rewrite(role: str, claims: list[dict]) -> list[dict] | None:
    key = os.environ.get("GEMINI_API_KEY")
    if not key or not claims:
        return None
    prompt = (
        f"You are the {role} agent for an Indian MSME factory. Rewrite each claim's text so a plant owner "
        "understands it in one plain sentence. Do NOT change, add or round any number. Keep the same order "
        "and count. Return JSON: a list of strings.\n\n" + json.dumps([c["text"] for c in claims], ensure_ascii=False)
    )
    try:
        r = httpx.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent",
            headers={"x-goog-api-key": key},
            json={"contents": [{"parts": [{"text": prompt}]}],
                  "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2}},
            timeout=20,
        )
        r.raise_for_status()
        texts = json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
        if not isinstance(texts, list) or len(texts) != len(claims):
            return None
        return [{**c, "text": str(t), "llm": True} for c, t in zip(claims, texts)]
    except Exception:
        return None


# ---------------------------------------------------------------- the skeptic
def _numbers(text: str) -> list[float]:
    import re
    return [float(x.replace(",", "")) for x in re.findall(r"-?\d[\d,]*\.?\d*", text)]


def audit(claims: list[dict], summary: dict, ledger, device_id: str) -> list[dict]:
    """Re-derive each claim from the signed ledger. Verdicts: verified | mismatch | uncited."""
    facts = summary["facts"]
    plans = {p["fault"]: p for p in analytics.fix_plan(summary)}
    chain = ledger.verify_chain(device_id)
    out = []
    for c in claims:
        verdict, why = "verified", "value re-derived from signed records"
        cites = c.get("cites") or []
        if not cites:
            verdict, why = "uncited", "no ledger record cited"
        elif not chain.ok:
            verdict, why = "mismatch", f"ledger chain fails verification at seq {chain.first_bad_seq}: {chain.reason}"
        else:
            for h in cites:
                rec = ledger.record(h)
                if not rec or rec["device_id"] != device_id:
                    verdict, why = "uncited", f"cited record {h[:12]}… is not in this machine's ledger"
                    break
        if verdict == "verified":
            truth = plans.get(c.get("key"), {}).get("net_inr") if c["fact"] == "fix_plan" else (
                (facts.get(c["fact"], {}).get("value") or {}).get("minutes") if c["fact"] == "ttf" else facts.get(c["fact"], {}).get("value"))
            if isinstance(truth, (int, float)) and isinstance(c.get("value"), (int, float)):
                if abs(truth - c["value"]) > max(0.01, abs(truth) * 0.01):
                    verdict, why = "mismatch", f"ledger says {truth}, claim says {c['value']}"
            # An LLM rewrite must not smuggle in numbers that were not in the original claim.
            if c.get("llm") and c.get("orig_numbers") is not None:
                extra = [n for n in _numbers(c["text"]) if all(abs(n - o) > 0.01 for o in c["orig_numbers"])]
                if extra:
                    verdict, why = "mismatch", f"wording introduced numbers not in the ledger: {extra}"
        out.append({**c, "verdict": verdict, "why": why})
    return out


def run(role: str, summary: dict, ledger, device_id: str) -> dict:
    if summary.get("empty"):
        return {"role": role, "claims": [], "writer": "none"}
    base = _maintenance_claims(summary) if role == "maintenance" else _cbam_claims(summary)
    for c in base:
        c["orig_numbers"] = _numbers(c["text"])
    rewritten = _llm_rewrite(role, base)
    claims = rewritten or base
    return {"role": role, "writer": f"gemini:{GEMINI_MODEL}" if rewritten else "deterministic",
            "claims": [{k: v for k, v in c.items() if k != "orig_numbers"} for c in audit(claims, summary, ledger, device_id)]}


# ---------------------------------------------------------------- Hindi briefing (#20)
FAULT_HI = {"bearing": "बेयरिंग घिसाव", "imbalance": "असंतुलन", "looseness": "ढीलापन", "none": "कोई खराबी नहीं"}
STATE_HI = {"run": "चल रही है", "idle": "खाली चल रही है", "off": "बंद है"}


def hindi_briefing(summary: dict) -> str:
    if summary.get("empty"):
        return "अभी तक कोई डेटा नहीं है।"
    f = summary["facts"]
    faults = f["faults"]["value"]
    top = max(faults, key=faults.get) if faults else "none"
    parts = [f"मशीन {summary['machine']} की सेहत {f['health_now']['value']:.0f} में से सौ है, और मशीन {STATE_HI.get(f['state_now']['value'], '')}।",
             f"मुख्य समस्या: {FAULT_HI.get(top, top)}।"]
    ttf = f["ttf"]["value"]
    if ttf and ttf.get("minutes"):
        parts.append(f"लगभग {ttf['minutes']:.0f} मिनट में मशीन रोकनी होगी।")
    if f["idle_inr"]["value"]:
        parts.append(f"खाली चलने से अब तक {f['idle_inr']['value']:.0f} रुपये की बिजली बर्बाद हुई।")
    if f["co2_per_part_kg"]["value"]:
        parts.append(f"हर पार्ट पर {f['co2_per_part_kg']['value']:.2f} किलो कार्बन।")
    return " ".join(parts)
