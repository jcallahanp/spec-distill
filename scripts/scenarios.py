"""Sample scenario specs from data/taxonomy.json (fixed seed). Writes data/scenarios.jsonl.

Usage: python scripts/scenarios.py [n=440] [seed=7] [out=data/scenarios.jsonl] [prefix=s]
Names are invented from word parts; nothing refers to a real company or person.
"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TAX = json.loads((ROOT / "data" / "taxonomy.json").read_text())

NAME_A = ["Larkspur", "Thistlewood", "Bramblecrest", "Corvane", "Tidemark", "Quillfield", "Ashgrove", "Wrenhollow",
          "Marrowby", "Kestrelline", "Duskfern", "Orrinwell", "Pellbrook", "Sablemere", "Vantrell", "Hollisford",
          "Grevatt", "Fenmarrow", "Ostlund", "Calderwick", "Brisbury", "Halvorn", "Merriwade", "Tolliver",
          "Juniperra", "Ravelstone", "Selkirk Bay", "Wexmoor", "Amberlane", "Northvale", "Coppergate", "Lindqvist",
          "Embervale", "Harrowgate", "Stillwater Ridge", "Mossbank", "Elderbrook", "Kinsella", "Rookfield", "Glimmerton"]
NAME_B = {"retail": ["Home Goods", "Outfitters", "Supply Co.", "Living"], "manufacturing": ["Industries", "Fabrication", "Machine Works", "Components"],
          "distribution": ["Distributors", "Wholesale", "Supply", "Trading"], "healthcare": ["Health", "Clinics", "Care Partners", "Medical Group"],
          "financial": ["Credit Union", "Leasing", "Financial", "Insurance Partners"], "higher_ed": ["College", "University", "Institute", "Academy"],
          "logistics": ["Logistics", "Freight", "Fulfilment", "Transport"], "saas": ["Software", "Labs", "Cloud", "Systems"],
          "public_sector": ["County", "City Services", "Transit Authority", "Water District"], "hospitality": ["Hotels", "Hospitality Group", "Dining Co.", "Venues"],
          "energy": ["Energy", "Solar", "Utilities", "Fuels"], "nonprofit": ["Foundation", "Alliance", "Food Network", "Association"]}
FIRST = ["Dana", "Sam", "Priya", "Marcus", "Elena", "Tomasz", "Aisha", "Ken", "Lucia", "Omar", "Grace", "Hiro", "Nadia", "Femi",
         "Ingrid", "Rafael", "Mei", "Jonah", "Sofia", "Darnell", "Anika", "Pavel", "Rosa", "Theo", "Leila", "Bruno", "Chloe",
         "Dev", "Maren", "Kwame", "Yuki", "Isabel", "Arjun", "Hannah", "Mateo", "Zara", "Callum", "Noor", "Felix", "Beatriz"]
LAST = ["Ruiz", "Okafor", "Nair", "Lindgren", "Haddad", "Kowalski", "Brennan", "Tanaka", "Ferreira", "Mensah", "Novak", "Castillo",
        "Abernathy", "Ishikawa", "Delacroix", "Osei", "Varga", "Quinlan", "Moreau", "Sandoval", "Petrov", "Achebe", "Holloway",
        "Strand", "Bianchi", "Kaur", "Whitfield", "Mbeki", "Larsen", "Duarte", "Ferris", "Yilmaz", "Calloway", "Ng", "Oyelaran"]


import os

OVER = json.loads(Path(os.environ["OVERSAMPLE"]).read_text()) if os.environ.get("OVERSAMPLE") else None


def pick(rng, items, weights=None):
    return rng.choices(items, weights=[(weights or {}).get(i["id"], i["p"]) if weights else i["p"] for i in items])[0]


def weighted_sample(rng, items, k, w):
    pool, out = list(items), []
    for _ in range(k):
        x = rng.choices(pool, weights=[w.get(i["id"], 1.0) for i in pool])[0]
        pool.remove(x)
        out.append(x)
    return out


def person(rng, used):
    while True:
        n = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        if n not in used and n.split()[0] not in {u.split()[0] for u in used}:
            used.add(n)
            return n


def scenario(rng, i, prefix):
    pair = rng.choice(TAX["system_pairs"])
    ind = rng.choice([x for x in TAX["industries"] if "any" in pair["fits"] or x["id"] in pair["fits"]])
    length = pick(rng, TAX["call_length"], OVER and OVER["length_weights"])
    mess = pick(rng, TAX["messiness"], OVER and OVER["messiness_weights"])
    k = rng.choice([1, 2, 2, 3, 3, 4])
    traits = (weighted_sample(rng, TAX["difficulty_traits"]["options"], k, OVER["trait_weights"]) if OVER
              else rng.sample(TAX["difficulty_traits"]["options"], k=k))
    n_cust = 4 if any(t["id"] == "many_participants" for t in traits) else rng.choice([2, 3] if any(t["id"] == "conflicting_speakers" for t in traits) else [1, 2, 2, 3])
    used = set()
    cust = [{"name": person(rng, used), "role": r} for r in rng.sample(TAX["customer_roles"], n_cust)]
    vendor = {"name": person(rng, used), "role": rng.choice(TAX["vendor_roles"])}
    extra = rng.choice(TAX["extra_system"]["options"]) if rng.random() < TAX["extra_system"]["p"] else None
    if OVER:  # 6-8 topics, always incl. the topics behind most coverage/open-question failures
        must = ["error_handling", "latency_sla", "success_criteria"]
        focus = must + rng.sample([t for t in TAX["topics"] if t not in must], k=rng.randint(3, 5))
    else:
        focus = rng.sample(TAX["topics"], k=rng.randint(4, 8))
    return {
        "scenario_id": f"{prefix}{i:04d}",
        "industry": ind["id"], "industry_label": rng.choice(ind["examples"]),
        "customer": f"{rng.choice(NAME_A)} {rng.choice(NAME_B[ind['id']])}",
        "systems": {"source": pair["source"], "target": pair["target"], "pair_id": pair["id"], "extra": extra},
        "participants": {"customer": cust, "vendor": vendor},
        "turns": rng.randint(*length["turns"]), "length": length["id"],
        "messiness": mess["id"], "messiness_desc": mess["desc"],
        "traits": [t["id"] for t in traits], "trait_desc": [t["desc"] for t in traits],
        "topics_discussed": focus,
        "date": f"2026-{rng.randint(1, 11):02d}-{rng.randint(1, 28):02d}",
        "start_offset_s": rng.randint(2, 15),
    }


def main(n=440, seed=7, out="data/scenarios.jsonl", prefix="s"):
    rng = random.Random(int(seed))
    rows = [scenario(rng, i, prefix) for i in range(int(n))]
    p = ROOT / out
    p.write_text("".join(json.dumps(r) + "\n" for r in rows))
    print(f"wrote {len(rows)} scenarios to {p}")


if __name__ == "__main__":
    main(*sys.argv[1:])
