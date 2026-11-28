#!/usr/bin/env python3
"""Trains Candor Mini: a small on-device language model for shop-floor and buyer questions, in English, Hindi and
Hinglish. It is an intent model (hashed character + word n-grams → multinomial logistic regression, trained here with
NumPy) plus slot extraction; the answers themselves are composed from signed records by server/mini.py, so the model
can route a question but never invent a number.

    python3 tools/train_mini.py            # writes server/fixtures/mini.json and prints held-out accuracy

The held-out set is made of *whole templates* the model never saw (not just new slot values), so the reported
accuracy measures generalisation to new phrasings.
"""
from __future__ import annotations

import base64
import json
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from server.mini import featurize, DIM  # noqa: E402  (shared featuriser: training and serving can't drift)

R = random.Random(7)
M = ["CNC-01", "CNC-02", "cnc 1", "cnc-1", "machine 1", "cnc 2", "machine 2", "CNC01"]
C = ["spindle bearing", "bearing", "tool insert", "insert", "tool", "spindle motor", "motor", "coolant pump", "pump", "drive belt",
     "belt", "ball screw", "lube unit"]
O = ["RF-2611", "NF-2612", "my order", "the Rhein order", "the Nordflansch order", "PO RF-2611"]
B = ["B-0248", "B-0249", "B-0250", "batch 250", "batch B-0249"]
D = ["2", "3", "5", "tomorrow", "next week", "in 4 days"]

T = {
    "credibility": ["can I trust this supplier", "why is the credibility score {n}", "how credible is Indore Components", "is this supplier reliable",
                    "explain the trust score", "what lowers their score", "should we keep buying from them", "supplier rating breakdown",
                    "why only grade B", "what would raise their credibility", "is the factory honest about its data", "trust level of this vendor",
                    "इस सप्लायर पर भरोसा कर सकते हैं क्या", "सप्लायर का भरोसा स्कोर क्यों कम है", "supplier pe bharosa kar sakte hai kya",
                    "inka credibility score kitna hai", "ye vendor reliable hai ya nahi", "trust score samjhao"],
    "delivery_status": ["where is my shipment", "how far along is {o}", "how many units are ready for {o}", "order update please", "where is {o}", "when will {o} arrive", "how many flanges delivered so far", "delivery status of {o}",
                        "how much of {o} is done", "has {o} shipped", "progress on {o}", "what is left to deliver", "track my order",
                        "{o} कब आएगा", "ऑर्डर कितना पूरा हुआ", "{o} ka status kya hai", "order kab tak aayega", "kitne pieces deliver hue",
                        "is {o} on schedule", "units produced for {o}"],
    "order_risk": ["will {o} be late", "what is the risk of a delay", "chance {o} ships on time", "is my delivery at risk",
                   "on time probability for {o}", "what could delay my order", "how likely is a late delivery", "biggest risk to {o}",
                   "क्या ऑर्डर लेट होगा", "डिलीवरी में देरी का खतरा", "order late hoga kya", "delay ka risk kitna hai", "will they miss the due date"],
    "quality_scrap": ["what is the scrap rate", "how is quality on {b}", "how many rejects last month", "quality trend", "scrap percentage",
                      "are defects going up", "how many complaints", "reject rate on {m}", "स्क्रैप कितना है", "क्वालिटी कैसी है",
                      "scrap kitna ho raha hai", "quality kaisi hai", "rejection rate batao"],
    "part_wear": ["health of each component", "which component is closest to failure", "predict part failures", "parts at risk on {m}", "show the wear map", "which parts will wear out", "condition of the {c} on {m}", "how worn is the {c}", "when should I replace the {c}",
                  "remaining life of {c}", "what needs replacing soon", "is the {c} ok", "wear status of {m}", "how many days left on the {c}",
                  "कौन सा पार्ट जल्दी खराब होगा", "{c} कितना घिस गया है", "{c} kab badalna hai", "kaunsa part ghis gaya hai",
                  "parts ki health dikhao", "tool life left"],
    "restart_cost": ["how much will it cost if the {c} fails", "cost to restart {m}", "what does a breakdown cost", "repair cost of {c}",
                     "fix now or run to failure", "money lost if {m} stops", "downtime cost", "how expensive is a {c} failure",
                     "{c} खराब हुआ तो कितना खर्च", "मशीन रुकने का नुकसान", "{c} kharab hua to kitna kharcha", "machine band hone ka nuksaan",
                     "restart karne me kitna paisa lagega"],
    "cheaper_parts": ["lower cost option for the {c}", "who sells {c} near Pithampur", "compare part prices for the {c}", "is there a cheaper {c}", "cheaper alternative for the {c}", "replacement options for {c}", "OEM vs equivalent {c}",
                      "where can I buy a {c}", "best value replacement", "refurbished {c} worth it", "suppliers for {c} in Indore",
                      "सस्ता {c} कहाँ मिलेगा", "{c} का विकल्प", "sasta {c} milega kya", "{c} ka replacement kya hai", "OEM lena chahiye ya local"],
    "upgrades": ["what upgrades should we do", "how can we save energy", "is a VFD worth it", "payback of an IE3 motor", "energy saving ideas",
                 "what investment pays back fastest", "modernise the machines", "reduce electricity bill", "बिजली कैसे बचाएँ",
                 "कौन सा अपग्रेड करें", "bijli bill kaise kam kare", "kaunsa upgrade karna chahiye", "power factor correction needed"],
    "fault_history": ["how many breakdowns did {m} have", "show the failure log", "error history of {m}", "how many times did the {c} fail", "repair history of {m}", "when did {m} last fail", "how reliable is {m} historically", "how many times has {m} broken down", "breakdown history of {m}", "how often does the {c} fail", "past faults",
                      "how prone is {m} to failure", "mtbf of the {c}", "list previous errors of the machine", "fault count last year",
                      "{m} कितनी बार खराब हुई", "पुराने फॉल्ट दिखाओ", "{m} kitni baar kharab hui", "purane breakdown dikhao", "machine ki galtiyan"],
    "finance": ["is the company financially healthy", "can they survive a breakdown", "financial condition of the supplier", "what is their margin",
                "how much cash buffer", "receivable days", "stress test", "are they financially stable", "कंपनी की आर्थिक हालत",
                "क्या कंपनी ब्रेकडाउन झेल पाएगी", "company ki financial condition", "paisa kitna hai unke paas", "financial health score"],
    "commitments": ["did they keep their promises", "which commitments were broken", "how reliable is {p}", "manager track record",
                    "what did they promise in the last meeting", "promises vs delivery", "commitment history", "who broke commitments",
                    "क्या वादे पूरे किए", "मैनेजर का रिकॉर्ड", "wade pure kiye kya", "meeting me kya promise kiya tha", "{p} ka record kaisa hai"],
    "energy_per_part": ["energy per good part", "why did {b} use more energy", "kwh per flange", "what is the +57 percent", "energy efficiency of {m}",
                        "electricity used per unit", "प्रति पीस बिजली", "{b} me zyada bijli kyun lagi", "per part energy kitni hai"],
    "carbon": ["carbon footprint per part", "co2 per flange", "emissions of {b}", "what is our CBAM number", "kg co2e per good unit",
               "embedded emissions", "कार्बन कितना है", "co2 kitna hai per piece", "carbon passport number"],
    "batch_status": ["is batch {b} ok", "show the passport of {b}", "which batches are quarantined", "status of {b}", "is {b} verified", "why is {b} quarantined", "can I trust {b}", "was {b} tampered", "batch passport for {b}",
                     "{b} का स्टेटस", "{b} verified hai kya", "{b} me tampering hui kya"],
    "machine_status": ["is {m} running", "how is {m} doing", "any alerts today", "health of {m} now", "current condition of the machines",
                       "what happened at 10:53", "मशीन अभी कैसी है", "{m} chal rahi hai kya", "aaj koi alert aaya kya"],
    "camera": ["show me the camera", "live view of the machine", "can I see the floor", "is there a camera", "camera feed",
               "कैमरा दिखाओ", "live dekh sakte hai kya", "camera on karo"],
    "compare": ["compare with other suppliers", "how do they rank in the cluster", "better suppliers nearby", "benchmark this supplier",
                "दूसरे सप्लायर से तुलना", "dusre supplier se compare karo", "cluster me rank kya hai"],
    "other": ["what is the weather today", "who won the cricket match", "tell me a joke", "hello", "hi there", "what is the capital of France",
              "write a poem", "how are you", "book a cab", "play some music", "what time is it in London", "translate this to French",
              "मौसम कैसा है", "कोई गाना सुनाओ", "aaj ka match kaun jeeta", "mujhe joke sunao", "recipe for biryani", "stock price of tata motors",
              "who is the prime minister", "help me with my homework", "good morning", "thank you", "how do I reset my password"],
    "whatif": ["suppose the {c} breaks", "simulate {m} going down for {d} days", "if {m} stops what happens to my order", "scenario: {c} failure", "run a breakdown simulation", "what if the {c} fails in {d} days", "what happens if {m} breaks {d}", "simulate a {c} failure", "if the bearing fails tomorrow",
               "impact of a breakdown on my order", "agar {c} {d} me kharab ho jaye to", "अगर {c} खराब हो जाए तो क्या होगा", "breakdown ka asar order par"],
}
P = ["A. Khan", "R. Patel", "S. Verma", "M. Joshi", "the maintenance lead", "the plant manager"]
K = {  # the words that carry each intent (EN / HI / Hinglish); mixed into filler to teach meaning, not templates
    "credibility": ["trust", "credible", "credibility", "reliable", "rating", "score", "honest", "trustworthy", "भरोसा", "bharosa", "vishwas", "reputation"],
    "delivery_status": ["deliver", "delivered", "shipped", "arrive", "status of order", "progress", "track", "pieces sent", "कब आएगा", "kab aayega", "dispatch"],
    "order_risk": ["late", "delay", "risk", "on time", "miss deadline", "due date", "देरी", "lete", "chance on time", "probability"],
    "quality_scrap": ["scrap", "reject", "defect", "quality", "complaint", "rejection", "स्क्रैप", "क्वालिटी", "kharab piece", "rework"],
    "part_wear": ["wear", "worn", "remaining life", "replace soon", "parts health", "घिस", "ghis", "life left", "condition of part", "wear out"],
    "restart_cost": ["cost", "restart", "breakdown cost", "repair cost", "downtime cost", "kharcha", "खर्च", "nuksaan", "expensive", "money lost"],
    "cheaper_parts": ["cheaper", "alternative", "replacement", "OEM", "equivalent", "sasta", "सस्ता", "refurbished", "buy part", "vendor for part"],
    "upgrades": ["upgrade", "save energy", "VFD", "IE3", "payback", "invest", "bijli bachao", "अपग्रेड", "modernise", "electricity bill"],
    "fault_history": ["broken down", "breakdown history", "faults", "how often fail", "mtbf", "prone", "errors", "kitni baar", "पुराने फॉल्ट", "past failures"],
    "finance": ["financial", "money", "cash", "margin", "receivable", "survive", "stable", "आर्थिक", "paisa", "stress test", "balance"],
    "commitments": ["promise", "commitment", "kept", "broke promise", "manager record", "meeting", "वादा", "wada", "track record", "assured"],
    "energy_per_part": ["energy per part", "kwh", "electricity per piece", "57 percent", "energy efficiency", "बिजली प्रति", "power per unit"],
    "carbon": ["carbon", "co2", "emissions", "cbam", "footprint", "कार्बन", "greenhouse", "kg co2e"],
    "batch_status": ["batch status", "quarantined", "verified batch", "tampered", "passport", "batch", "बैच", "withheld"],
    "machine_status": ["running", "machine now", "alerts", "current condition", "health now", "मशीन अभी", "chal rahi", "10:53"],
    "camera": ["camera", "live view", "video", "see the floor", "कैमरा", "dekhna", "feed", "watch live"],
    "compare": ["compare", "rank", "benchmark", "other suppliers", "better supplier", "तुलना", "competitors", "peers"],
    "other": ["weather", "cricket", "joke", "movie", "song", "recipe", "politics", "news", "hello", "thanks", "मौसम", "gaana", "homework", "password", "football"],
    "whatif": ["what if", "simulate", "agar", "अगर", "suppose", "if it fails", "scenario", "impact of failure"],
}
FILL = ["the", "please", "can you", "tell me", "about", "for", "our", "this", "supplier", "machine", "bhai", "kya", "hai", "batao", "now", "today",
        "क्या", "है", "बताओ", "with", "on", "show", "me", "quickly", "i want to know"]


def fill(t: str) -> str:
    return (t.replace("{m}", R.choice(M)).replace("{c}", R.choice(C)).replace("{o}", R.choice(O)).replace("{b}", R.choice(B))
            .replace("{d}", R.choice(D)).replace("{p}", R.choice(P)).replace("{n}", str(R.randint(40, 95))))


def noise(s: str) -> str:
    r = R.random()
    if r < 0.15 and len(s) > 8:                          # drop a character (typo)
        i = R.randrange(len(s)); s = s[:i] + s[i + 1:]
    elif r < 0.3:
        s = s.upper() if R.random() < 0.3 else s.capitalize()
    if R.random() < 0.3:
        s += R.choice(["?", " please", " pls", " now", "??", " batao", " bhai"])
    if R.random() < 0.15:
        s = R.choice(["hey ", "candor ", "tell me ", "quick question: ", "bhai "]) + s
    return s


def build():
    train, test = [], []
    for intent, temps in T.items():
        temps = temps[:]
        R.shuffle(temps)
        k = max(2, len(temps) // 5)                       # ~20% of templates held out entirely
        for i, t in enumerate(temps):
            dst = test if i < k else train
            for _ in range(6 if dst is test else 26):
                dst.append((noise(fill(t)), intent))
        for _ in range(160):                              # keyword-in-context examples (train only)
            words = R.sample(FILL, R.randint(1, 4)) + [R.choice(K[intent])] + ([fill(R.choice(["{m}", "{c}", "{o}", "{b}"]))] if R.random() < 0.4 else [])
            R.shuffle(words)
            train.append((noise(" ".join(words)), intent))
    return train, test


def train_lr(X, y, n_cls, epochs=60, lr=1.2, l2=3e-5):
    W = np.zeros((X.shape[1], n_cls), np.float32); b = np.zeros(n_cls, np.float32)
    idx = np.arange(len(y))
    for ep in range(epochs):
        np.random.default_rng(ep).shuffle(idx)
        for s in range(0, len(idx), 64):
            j = idx[s:s + 64]
            z = X[j] @ W + b
            z -= z.max(1, keepdims=True); p = np.exp(z); p /= p.sum(1, keepdims=True)
            p[np.arange(len(j)), y[j]] -= 1
            W -= lr * (X[j].T @ p / len(j) + l2 * W); b -= lr * p.mean(0)
    return W, b


def main():
    train, test = build()
    intents = list(T)
    Xtr = np.stack([featurize(s) for s, _ in train]); ytr = np.array([intents.index(i) for _, i in train])
    Xte = np.stack([featurize(s) for s, _ in test]); yte = np.array([intents.index(i) for _, i in test])
    W, b = train_lr(Xtr, ytr, len(intents))
    acc = lambda X, y: float(((X @ W + b).argmax(1) == y).mean())
    te = acc(Xte, yte)
    per = {it: float(((Xte[yte == k] @ W + b).argmax(1) == k).mean()) for k, it in enumerate(intents)}
    W16 = W.astype(np.float16)
    out = {"name": "Candor Mini", "version": "1.0", "kind": "intent model: hashed char 2–4-grams + word 1–2-grams → softmax regression",
           "languages": ["English", "Hindi", "Hinglish"], "dim": DIM, "intents": intents,
           "train_examples": len(train), "heldout_examples": len(test), "heldout_template_accuracy": round(te, 4),
           "train_accuracy": round(acc(Xtr, ytr), 4), "per_intent_heldout": {k: round(v, 3) for k, v in per.items()},
           "params": int(W.size + b.size), "W": base64.b64encode(W16.tobytes()).decode(), "b": b.round(5).tolist()}
    p = Path(__file__).resolve().parent.parent / "server" / "fixtures" / "mini.json"
    p.write_text(json.dumps(out, separators=(",", ":")))
    print(f"train {len(train)} · held-out {len(test)} (unseen templates) · held-out accuracy {te:.3f} · train {out['train_accuracy']:.3f} · "
          f"{out['params']:,} parameters · {p.stat().st_size / 1024:.0f} KB")
    print("weakest intents:", sorted(per.items(), key=lambda x: x[1])[:4])


if __name__ == "__main__":
    main()
