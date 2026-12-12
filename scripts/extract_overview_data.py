import json, os, re, argparse
from collections import defaultdict

EXCLUDED_CULTURES = {"western_SnT", "western_hlad", "western_rey", "chinese_contemporary", "kamilaroi"}

CULTURE_DISPLAY_NAMES = {
    "anutan": "Anutan", "arabic_al-sufi": "Arabic (Al-Sufi)",
    "arabic_ancient": "Arabic (Ancient)", "arabic_arabian_peninsula": "Arabic (Arabian Peninsula)",
    "arabic_lunar_stations": "Arabic (Lunar Stations)", "aztec": "Aztec",
    "belarusian": "Belarusian", "blackfoot": "Blackfoot", "boorong": "Boorong",
    "bugis": "Bugis", "chinese": "Chinese", "egyptian": "Egyptian",
    "hawaiian_starlines": "Hawaiian", "indian": "Indian", "inuit": "Inuit",
    "japanese_moon_stations": "Japanese", "korean": "Korean", "lokono": "Lokono",
    "macedonian": "Macedonian", "mandar": "Mandar", "maori": "Māori",
    "mongolian": "Mongolian", "navajo": "Navajo", "norse": "Norse",
    "northern_andes": "Northern Andes", "romanian": "Romanian", "ruelle": "Ruelle",
    "sami": "Sámi", "sardinian": "Sardinian", "siberian": "Siberian",
    "tongan": "Tongan", "tukano": "Tukano", "tupi": "Tupí", "western": "Western",
}

# Approximate geographic coordinates per culture (lat, lon)
CULTURE_COORDS = {
    "anutan":                  (-11.6, 169.9),
    "arabic_al-sufi":          (32.7,  51.7),
    "arabic_ancient":          (25.0,  45.0),
    "arabic_arabian_peninsula":(24.0,  46.0),
    "arabic_lunar_stations":   (26.0,  50.0),
    "aztec":                   (19.4,  -99.1),
    "belarusian":              (53.9,  27.6),
    "blackfoot":               (48.7, -113.0),
    "boorong":                 (-36.4, 141.5),
    "bugis":                   (-3.5,  119.0),
    "chinese":                 (35.0,  105.0),
    "egyptian":                (26.0,  30.0),
    "hawaiian_starlines":      (20.8, -156.3),
    "indian":                  (20.0,  78.0),
    "inuit":                   (63.0,  -85.0),
    "japanese_moon_stations":  (37.5,  137.0),
    "korean":                  (37.0,  127.0),
    "lokono":                  (6.0,   -57.0),
    "macedonian":              (41.6,  21.7),
    "mandar":                  (-3.0,  119.0),
    "maori":                   (-41.0, 174.0),
    "mongolian":               (46.0,  105.0),
    "navajo":                  (36.0, -108.0),
    "norse":                   (60.0,  15.0),
    "northern_andes":          (0.0,   -78.0),
    "romanian":                (45.9,  24.9),
    "ruelle":                  (48.8,   2.3),
    "sami":                    (68.0,  25.0),
    "sardinian":               (40.0,   9.0),
    "siberian":                (60.0,  100.0),
    "tongan":                  (-20.0,-175.0),
    "tukano":                  (1.0,  -70.0),
    "tupi":                    (-10.0, -52.0),
    "western":                 (48.0,  10.0),
}

MAX_EDGES_PER_CULTURE = 600


def stripJsonComments(rawText):
    return re.sub(r'#[^\n]*', '', rawText)


def diceCoefficient(setA, setB):
    total = len(setA) + len(setB)
    if total == 0: return 0.0
    return round((2 * len(setA & setB)) / total, 4)


def loadStarNames(repoPath):
    """Parse common_names.tab to build HIP -> primary star name mapping."""
    names = {}
    path = os.path.join(repoPath, "common_names.tab")
    if not os.path.exists(path):
        return names
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 4:
            continue
        obj_id = parts[0]
        name   = parts[1]
        kind   = parts[3] if len(parts) > 3 else ""
        if obj_id.startswith("HIP") and kind == "star":
            # Only store first (most important) name per HIP
            try:
                hip = int(obj_id.replace("HIP", "").strip())
                if hip not in names:
                    names[hip] = name
            except ValueError:
                pass
    return names


def extractIntro(repoPath, cultureName):
    """Extract first sentence/paragraph from description.md ## Introduction section."""
    md_path = os.path.join(repoPath, cultureName, "description.md")
    if not os.path.exists(md_path):
        return ""
    lines = open(md_path, encoding="utf-8").readlines()
    in_intro = False
    intro_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped == "## Introduction":
            in_intro = True
            continue
        if in_intro:
            if stripped.startswith("##"):  # next section
                break
            if stripped:
                intro_lines.append(stripped)
                if len(intro_lines) >= 2:
                    break
    return " ".join(intro_lines)[:300]


def extractCultureData(repoPath):
    if not os.path.isdir(repoPath):
        print(f"ERROR: Repo not found at '{repoPath}'")
        return None

    starNames = loadStarNames(repoPath)
    print(f"Loaded {len(starNames)} star names from common_names.tab")

    cultureDirs = sorted([
        d for d in os.listdir(repoPath)
        if os.path.isdir(os.path.join(repoPath, d))
        and not d.startswith(".")
        and d not in EXCLUDED_CULTURES
    ])

    print(f"Found {len(cultureDirs)} culture folders (after exclusions)\n")

    cultureGraph = {}

    for name in cultureDirs:
        indexPath = os.path.join(repoPath, name, "index.json")
        if not os.path.exists(indexPath):
            print(f"  SKIP {name}: no index.json")
            continue

        try:
            raw = open(indexPath, encoding="utf-8").read()
            parsed = json.loads(stripJsonComments(raw))
            constellations = parsed.get("constellations", [])

            starSet  = set()
            edgeList = []
            # star -> list of constellation names it belongs to
            starToConst = defaultdict(list)
            constDetails = []

            for con in constellations:
                cn = con.get("common_name", {})
                if isinstance(cn, list):
                    cn = cn[0] if cn else {}
                constName = cn.get("english") or cn.get("native") or cn.get("pronounce") or con.get("id", "?")

                conStars = set()
                for seg in con.get("lines", []):
                    starIds = [p for p in seg if isinstance(p, int)]
                    for s in starIds:
                        starSet.add(s)
                        conStars.add(s)
                        starToConst[s].append(constName)
                    for i in range(len(starIds) - 1):
                        edgeList.append([starIds[i], starIds[i + 1]])

                constDetails.append({
                    "name":  constName,
                    "stars": list(conStars),
                    "id":    con.get("id", ""),
                })

            # Build per-star degree within this culture
            degreeMap = defaultdict(int)
            for a, b in edgeList:
                degreeMap[a] += 1
                degreeMap[b] += 1

            # classification
            classification = parsed.get("classification", "unknown")
            if isinstance(classification, list):
                classification = ",".join(classification)

            lat, lon = CULTURE_COORDS.get(name, (0, 0))
            intro = extractIntro(repoPath, name)

            cultureGraph[name] = {
                "stars":             list(starSet),
                "edges":             edgeList[:MAX_EDGES_PER_CULTURE],
                "num_constellations": len(constellations),
                "region":            parsed.get("region", "Unknown"),
                "classification":    classification,
                "lat":               lat,
                "lon":               lon,
                "intro":             intro,
                "star_degree":       dict(degreeMap),           # {hip: degree}
                "star_to_const":     {str(k): v for k, v in starToConst.items()},  # {hip_str: [const_names]}
                "constellations":    constDetails,              # [{name, stars, id}]
            }

            print(f"  OK  {name:40s}  {len(starSet):4d} stars  {len(edgeList):4d} edges  "
                  f"{len(constellations):3d} consts  [{classification}]")

        except Exception as e:
            print(f"  ERR {name}: {e}")
            import traceback; traceback.print_exc()

    return cultureGraph, starNames


def buildSimilarityMatrix(cultureGraph, cultureList):
    starSets = {c: set(cultureGraph[c]["stars"]) for c in cultureList}
    return {
        a: {b: diceCoefficient(starSets[a], starSets[b]) for b in cultureList}
        for a in cultureList
    }


def buildStarCultureMatrix(cultureGraph, cultureList, starNames, topN=80):
    """Build a star × culture usage matrix for the top N most-shared stars."""
    starCount = defaultdict(int)
    for c in cultureList:
        for s in cultureGraph[c]["stars"]:
            starCount[s] += 1

    topStars = sorted(starCount, key=lambda s: -starCount[s])[:topN]

    matrix = {}
    for s in topStars:
        row = {}
        for c in cultureList:
            deg = cultureGraph[c]["star_degree"].get(s, 0)
            row[c] = deg  # 0 = not used, >0 = degree (connections) in that culture
        matrix[s] = row

    starLabels = {s: starNames.get(s, f"HIP {s}") for s in topStars}
    return {
        "stars":       topStars,
        "star_labels": starLabels,
        "matrix":      {str(s): matrix[s] for s in topStars},
        "star_culture_count": {str(s): starCount[s] for s in topStars},
    }


def runExtraction(repoPath, outputPath):
    result = extractCultureData(repoPath)
    if result is None: return
    cultureGraph, starNames = result

    cultureList = sorted(cultureGraph.keys())
    print(f"\nComputing {len(cultureList)}x{len(cultureList)} Dice similarity matrix...")
    similarityMatrix = buildSimilarityMatrix(cultureGraph, cultureList)

    print("Building star × culture usage matrix (top 80 stars)...")
    starMatrix = buildStarCultureMatrix(cultureGraph, cultureList, starNames, topN=80)

    payload = {
        "cultures":      cultureList,
        "names":         CULTURE_DISPLAY_NAMES,
        "matrix":        similarityMatrix,
        "graph":         cultureGraph,
        "star_matrix":   starMatrix,
    }

    outDir = os.path.dirname(outputPath)
    if outDir: os.makedirs(outDir, exist_ok=True)

    with open(outputPath, "w", encoding="utf-8") as f:
        json.dump(payload, f)

    kb = os.path.getsize(outputPath) / 1024
    print(f"\nSaved {len(cultureList)} cultures → {outputPath}  ({kb:.1f} KB)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="./stellarium-skycultures")
    ap.add_argument("--out",  default="./data/overview_data.json")
    args = ap.parse_args()
    runExtraction(args.repo, args.out)
