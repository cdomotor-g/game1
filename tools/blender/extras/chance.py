"""Somebody nobody wrote: a recipe drawn by lot, for mix.py --random. The same seed always gives the same person. A look at one before it goes in recipes.json is still yours to take."""
import random

SKIN = ["#edc8aa", "#e6bd9c", "#dcb08c", "#d2a27c", "#c08a62", "#a3714c", "#8a5a3c", "#6e4630", "#583625"]
HAIR = {"light": ["#d0ab6c", "#a8562c", "#8a5a34", "#6b4426", "#4a3020"], "dark": ["#3a261a", "#2a1d16", "#1d1512"]}
EYES = {"light": ["#5c7a8a", "#55704e", "#6a7a74", "#5a3a22"], "dark": ["#3a2618", "#2e1f15", "#4a3020"]}
CLOTH = ["#7d4a3a", "#6f6d50", "#4a6076", "#5e4a62", "#8a7a58", "#a88a4a", "#6a7352", "#8c5a4a", "#5a6a4a", "#9aa7a8", "#4a5560", "#a34a32", "#6d5a44"]
PALE, DEEP = ["#cfc3a4", "#c9b78e", "#d9ccab", "#b9ab88"], ["#4a4238", "#5a4a38", "#3b352e", "#5f5a42", "#4d4436", "#5a3322"]
WEARS = {
    "m": [(["shirt", "vest", "belt", "breeches"], 3), (["shirt2", "vest", "rope", "barefoot"], 2), (["tunic", "trousers"], 3), (["shirt", "robe", "rope"], 1), (["shirt2", "belt", "barefoot"], 2), (["shirt", "vest", "belt", "wraps"], 2)],
    "w": [(["gown", "skirt", "girdle"], 3), (["gown", "tiers", "sash"], 2), (["laced", "skirt", "apron"], 2), (["laced", "skirt", "girdle"], 2), (["gown", "skirt", "sash", "shawl"], 1), (["laced", "leggings"], 1)]}
STYLE = {"m": ["crop", "swept", "side", "curls", "back"], "w": ["bun", "loose", "bob", "plait", "crown", "back"], "boy": ["mop", "curls", "crop"], "girl": ["pigtails", "plait", "bob"]}


def recipe(seed):
    r = random.Random(seed * 7919 + 13)
    sex, child = r.choice("mw"), r.random() < 0.2
    years = r.randint(5, 11) if child else r.choice([r.randint(18, 32), r.randint(30, 52), r.randint(50, 72)])
    k = r.randrange(len(SKIN))
    kin = "light" if k < 4 else "dark"
    c = lambda pool: r.choice(pool)
    near = lambda a: round(r.uniform(-a, a), 2)
    q = {"id": f"chance-{seed}", "where": ["streets"], "sex": sex, "seed": 1000 + seed, "years": years, "skin": SKIN[k],
         "hair": c(STYLE[("boy" if sex == "m" else "girl") if child else sex]), "hairColour": c(HAIR[kin]), "eyes": c(EYES[kin]),
         "face": {"noseWide": round(r.uniform(-0.3, 0.4) + (0.5 if k > 5 else 0), 2), "lips": round(r.uniform(-0.5, 0.4) + (0.5 if k > 5 else 0), 2), "noseLong": near(0.6), "cheek": near(0.6), "broad": near(0.6), "jaw": near(0.5), "brow": near(0.3), "browUp": 0.5, "smile": round(r.uniform(0, 0.5), 2)}}
    if child:
        q["child"] = True
        q["face"] = {"cheek": round(r.uniform(0.3, 0.9), 2), "smile": round(r.uniform(0.7, 1.2), 2), "browUp": 1.0, "noseWide": round(max(0, q["face"]["noseWide"]), 2)}
        q["wears"] = c([["tunic", "trousers"], ["shirt", "barefoot"], ["shirt2", "vest", "belt", "breeches"]] if sex == "m" else [["gown", "skirt", "sash"], ["gown", "tiers", "sash"], ["gown", "skirt", "apron"]])
    else:
        q["lines"] = round(max(0.0, min(1.0, (years - 26) / 44)), 2)
        if years > 45:
            q["grey"] = round(min(0.95, (years - 45) / 25 + r.uniform(-0.1, 0.2)), 2)
        if sex == "m":
            if years > 40 and r.random() < 0.4:
                q["hair"] = c(["ring", "bald"])
            if r.random() < 0.55:
                q["beard"] = c(["short", "full", "tash"])
        lots = WEARS[sex]
        q["wears"] = r.choices([w for w, _ in lots], [n for _, n in lots])[0]
        q["build"] = {"stout": near(0.5), "belly": round(r.uniform(0, 0.8) if years > 35 else 0, 2), "limbs": near(0.4)}
        q["height"] = round(r.uniform(0.95, 1.02), 3)
    main = c(CLOTH)
    q["colours"] = {"A": c(PALE) if "vest" in q["wears"] else main, "B": c(PALE) if "gown" in q["wears"] else c(DEEP), "C": c(DEEP + [main]) if sex == "m" else c(CLOTH + DEEP), "V": c(["#5c2f2a", "#5e3b22", "#4a5560", "#6a4a30"]), "S": c(CLOTH + DEEP), "P": c(PALE), "D": c(PALE), "R": "#a08a5e"}
    return q
