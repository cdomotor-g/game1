"""What the extras wear: pieces of the finished people's clothes, each with the colours it can be dyed. A garment is a list of pieces:
    (person, part, triangles kept, how it is coloured, {options})
Coloured: "skin"; a slot name, when the whole piece is one stuff (its own light and dark is kept, its colour is the recipe's); or a list of (the picture's own colour, slot), when several stuffs share a piece.
Only pieces that are whole without what the hero wore over them are here: the hidden parts of the finished people were cut away. Nothing a hero is known by (the gold band, the meander hem, the red shawl
with its fringe, the thread, the swords and packs) goes in without being changed.
"""
PEASANT = [("#a89c7c", "A"), ("#33220f", "B"), ("#6e4a1c", "L"), ("#b9c4c4", "M")]
RANGER = [("#3f8a2a", "A"), ("#0c3a26", "C"), ("#7a4022", "L"), ("#b9c4c4", "M")]

M, W = "m", "w"

GARMENTS = {
    # ---- men: tops (with the arms and hands that go with them)
    "shirt": (M, [("odysseus", "Odysseus_Waistcoat", 900, "A"), ("odysseus", "Odysseus_Sleeves", 420, "A"), ("odysseus", "Odysseus_SleeveRolls", 260, "A"), ("odysseus", "Odysseus_Chest", 520, "skin"),
                  ("odysseus", "Odysseus_Hands", 1100, "skin")]),
    "shirt2": (M, [("telemachus", "Telemachus_Waistcoat", 900, "A"), ("telemachus", "Telemachus_Sleeves", 420, "A"), ("telemachus", "Telemachus_SleeveRolls", 260, "A"), ("telemachus", "Telemachus_Chest", 520, "skin"),
                   ("telemachus", "Telemachus_Hands", 1100, "skin"), ("telemachus", "Telemachus_Armhole", 130, "A")]),
    "tunic": (M, [("peasant-man", "Male_Peasant_Body", 1700, PEASANT), ("peasant-man", "Male_Peasant_Arms", 900, PEASANT, {"mat": "Peasant"}), ("peasant-man", "Male_Peasant_Arms", 1300, "skin", {"mat": "Regular"}), ("odysseus", "Odysseus_Chest", 520, "skin", {"above": 1.455, "under": 1})]),
    "jerkin": (M, [("ranger-man", "Male_Ranger_Body", 1500, RANGER), ("ranger-man", "Male_Ranger_Arms", 900, RANGER, {"mat": "Ranger"}), ("ranger-man", "Male_Ranger_Arms", 1300, "skin", {"mat": "Regular"}), ("odysseus", "Odysseus_Chest", 520, "skin", {"above": 1.455, "under": 1}),
                   ("ranger-man", "Male_Ranger_Arms_Bracer", 900, [("#7a4022", "L"), ("#b9c4c4", "M")])]),
    # ---- men: over the top
    "vest": (M, [("over", "Waistcoat", 0, "V", {"off": 0.008, "mask": "vest"})]),
    "belt": (M, [("odysseus", "Odysseus_Belt", 420, "L")]),
    "rope": (M, [("athena-mentor", "Mentor_Rope", 700, "R")]),
    "pouch": (M, [("athena-mentor", "Mentor_Pouch", 200, "L")]),
    "hood": (M, [("corin-vale", "Corin_Hood", 900, "H")]),
    "cowl": (M, [("telemachus", "Telemachus_Cowl", 800, "H")]),
    "scarf": (M, [("athena-mentor", "Mentor_Neckerchief", 640, "S")]),
    "cloak": (M, [("corin-vale", "Corin_Cloak", 1100, "K"), ("corin-vale", "Corin_Hood", 900, "K")]),
    "jacket": (M, [("over", "Waistcoat", 0, "K", {"off": 0.012, "mask": "coat"}), ("sewn", "sleeves", 0, "K", {"cuff": 0.0}), ("sewn", "tails", 0, "K", {"hem": 0.86, "full": 0.35}), ("sewn", "collar", 0, "K")]),
    "coat": (M, [("over", "Waistcoat", 0, "K", {"off": 0.012, "mask": "coat"}), ("sewn", "sleeves", 0, "K", {"cuff": 0.11}), ("sewn", "tails", 0, "K", {"hem": 0.46}), ("sewn", "collar", 0, "K")]),
    "weskit": (M, [("over", "Waistcoat", 0, "V", {"off": 0.010, "mask": "weskit"})]),
    "tabard": (M, [("sewn", "sleeves", 0, "H"), ("over", "Waistcoat", 0, "V", {"off": 0.014, "mask": "tabard"}), ("sewn", "tails", 0, "V", {"hem": 0.60, "gap": 5, "full": 0.6}), ("sewn", "collar", 0, "H", {"gap": 8})]),
    "msash": (M, [("ariadne", "Ariadne_Sash", 520, "S", {"gap": 0.014}), ("ariadne", "Ariadne_SashEnd0", 130, "S"), ("ariadne", "Ariadne_SashEnd1", 130, "S")]),
    "mapron": (M, [("penelope", "Penelope_Apron", 900, "P"), ("penelope", "Penelope_Cord", 420, "P")]),
    "cutlass": (None, [("sewn", "cutlass0", 0, "L"), ("sewn", "cutlass1", 0, "M"), ("sewn", "cutlass2", 0, "M")]),
    # ---- men: legs
    "breeches": (M, [("telemachus", "Telemachus_Breeches", 760, "C"), ("telemachus", "Telemachus_Shins", 400, "D"), ("telemachus", "Telemachus_Shafts", 700, "L"), ("telemachus", "Telemachus_Boots", 720, "L")]),
    "barefoot": (M, [("odysseus", "Odysseus_Breeches", 700, "C"), ("odysseus", "Odysseus_Cuffs", 320, "C"), ("odysseus", "Odysseus_Shins", 1300, "skin")]),
    "trousers": (M, [("peasant-man", "Male_Peasant_Legs", 700, "C"), ("peasant-man", "Male_Peasant_Feet", 1100, [("#6e4a1c", "L"), ("#33220f", "L"), ("#b9c4c4", "M")])]),
    "wraps": (M, [("athena-mentor", "Mentor_Breeches", 460, "C"), ("athena-mentor", "Mentor_Rags", 640, "D"), ("athena-mentor", "Mentor_Boots", 760, "L")]),
    "kilt": (M, [("theseus", "Theseus_Skirt", 1100, "C", {"flat": (0.0, 0.62, 0.26, 0.72)}), ("theseus", "Theseus_Shins", 1200, "skin"), ("theseus", "Theseus_Sandals", 800, "L")]),
    "robe": (M, [("made", "skirt", 0, "A", {"hem": 0.17, "pleats": 16}), ("athena-mentor", "Mentor_Boots", 760, "L"), ("athena-mentor", "Mentor_Rags", 420, "D")]),
    # ---- women: tops
    "gown": (W, [("ariadne", "Ariadne_Gown", 1300, "A", {"even": 1}), ("ariadne", "Ariadne_SleeveIn_l", 100, "A"), ("ariadne", "Ariadne_SleeveIn_r", 100, "A"), ("ariadne", "Ariadne_Cuff_l", 170, "B"), ("ariadne", "Ariadne_Cuff_r", 170, "B"),
                 ("ariadne", "Ariadne_Neckband", 190, "B"), ("ariadne", "Ariadne_Skin", 800, "skin"), ("ariadne", "Ariadne_Hands", 1300, "skin")]),
    "bodice": (W, [("athena-goddess", "Goddess_Bodice", 800, "A"), ("athena-goddess", "Goddess_Upper", 1200, "skin"), ("athena-goddess", "Goddess_Hands", 1400, "skin")]),
    "laced": (W, [("peasant-woman", "Female_Peasant_Body", 1300, PEASANT), ("peasant-woman", "Female_Peasant_Arms", 1500, PEASANT, {"within": 0.615}), ("ariadne", "Ariadne_Hands", 1300, "skin")]),
    "leathers": (W, [("ranger-woman", "Female_Ranger_Body", 1500, RANGER), ("ranger-woman", "Female_Ranger_Arms", 900, RANGER, {"mat": "Ranger"}), ("ranger-woman", "Female_Ranger_Arms", 1300, "skin", {"mat": "Regular"}),
                     ("ranger-woman", "Female_Ranger_Arms_Bracer", 900, [("#7a4022", "L"), ("#b9c4c4", "M")])]),
    # ---- women: over
    "sash": (W, [("ariadne", "Ariadne_Sash", 520, "S")]),
    "sashends": (W, [("ariadne", "Ariadne_SashEnd0", 130, "S"), ("ariadne", "Ariadne_SashEnd1", 130, "S")]),
    "girdle": (W, [("athena-goddess", "Goddess_Girdle", 340, "S")]),
    "shawl": (W, [("penelope", "Penelope_Shawl", 1500, "S"), ("penelope", "Penelope_Knot", 100, "S")]),
    "apron": (W, [("penelope", "Penelope_Apron", 900, "P"), ("penelope", "Penelope_Cord", 420, "P")]),
    # ---- women: below
    "tiers": (W, [("ariadne", "Ariadne_Tier_ochre", 620, "C", {"even": 1}), ("ariadne", "Ariadne_Tier_cream_a", 520, "C", {"even": 1}), ("ariadne", "Ariadne_Tier_rust", 520, "C", {"even": 1}), ("ariadne", "Ariadne_Tier_cream_b", 520, "C", {"even": 1}),
                  ("ariadne", "Ariadne_Tier_slate", 520, "C", {"even": 1}), ("ariadne", "Ariadne_Slipper_l", 400, "L"), ("ariadne", "Ariadne_Slipper_r", 400, "L"), ("ariadne", "Ariadne_Leg_l", 100, "skin"), ("ariadne", "Ariadne_Leg_r", 100, "skin")]),
    "skirt": (W, [("made", "skirt", 0, "C", {"hem": 0.24}), ("penelope", "Penelope_Shoe_l", 420, "L"), ("penelope", "Penelope_Shoe_r", 420, "L"), ("athena-goddess", "Goddess_Leg_l", 380, "skin", {"above": 0.05, "below": 0.46}),
                  ("athena-goddess", "Goddess_Leg_r", 420, "skin", {"above": 0.05, "below": 0.46})]),
    "leggings": (W, [("peasant-woman", "Female_Peasant_Legs", 800, "C"), ("peasant-woman", "Female_Peasant_Feet", 1100, [("#6e4a1c", "L"), ("#33220f", "L"), ("#b9c4c4", "M")])]),
}
