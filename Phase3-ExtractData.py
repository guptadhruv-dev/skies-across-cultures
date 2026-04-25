import json, os, re, csv, argparse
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

CULTURE_COORDS = {
    "anutan": (-11.6, 169.9), "arabic_al-sufi": (32.7, 51.7),
    "arabic_ancient": (25.0, 45.0), "arabic_arabian_peninsula": (24.0, 46.0),
    "arabic_lunar_stations": (26.0, 50.0), "aztec": (19.4, -99.1),
    "belarusian": (53.9, 27.6), "blackfoot": (48.7, -113.0),
    "boorong": (-36.4, 141.5), "bugis": (-3.5, 119.0), "chinese": (35.0, 105.0),
    "egyptian": (26.0, 30.0), "hawaiian_starlines": (20.8, -156.3),
    "indian": (20.0, 78.0), "inuit": (63.0, -85.0),
    "japanese_moon_stations": (37.5, 137.0), "korean": (37.0, 127.0),
    "lokono": (6.0, -57.0), "macedonian": (41.6, 21.7), "mandar": (-3.0, 119.0),
    "maori": (-41.0, 174.0), "mongolian": (46.0, 105.0), "navajo": (36.0, -108.0),
    "norse": (60.0, 15.0), "northern_andes": (0.0, -78.0), "romanian": (45.9, 24.9),
    "ruelle": (48.8, 2.3), "sami": (68.0, 25.0), "sardinian": (40.0, 9.0),
    "siberian": (60.0, 100.0), "tongan": (-20.0, -175.0), "tukano": (1.0, -70.0),
    "tupi": (-10.0, -52.0), "western": (48.0, 10.0),
}

MAX_EDGES_PER_CONSTELLATION = 200

GREEK_ABBREV = {
    "alf": "alp", "alp": "alp", "bet": "bet", "gam": "gam", "del": "del",
    "eps": "eps", "eta": "eta", "zet": "zet", "tet": "the", "the": "the",
    "iot": "iot", "kap": "kap", "lam": "lam", "mu.": "mu",  "mu":  "mu",
    "nu.": "nu",  "nu":  "nu",  "ksi": "xi",  "xi":  "xi",  "omi": "omi",
    "pi.": "pi",  "pi":  "pi",  "rho": "rho", "sig": "sig", "tau": "tau",
    "ups": "ups", "phi": "phi", "chi": "chi", "psi": "psi", "ome": "ome",
}


def stripJsonComments(rawText):
    return re.sub(r'#[^\n]*', '', rawText)


def buildHygLookups(hygPath):
    hipToCoords = {}
    hdToHip     = {}
    properToHip = {}
    bayerToHip  = {}

    hygCsvPath = None
    for candidate in [
        os.path.join(hygPath, "hyg", "v3", "hyg_v3.csv"),
        os.path.join(hygPath, "hygdata_v3.csv"),
    ]:
        if os.path.exists(candidate):
            hygCsvPath = candidate
            break

    if hygCsvPath is None:
        for root, _, files in os.walk(hygPath):
            for filename in files:
                if filename.endswith(".csv") and "hyg" in filename.lower():
                    hygCsvPath = os.path.join(root, filename)
                    break
            if hygCsvPath:
                break

    if hygCsvPath is None:
        print(f"  ERROR: HYG CSV not found under {hygPath}")
        return hipToCoords, hdToHip, properToHip, bayerToHip

    print(f"Loading HYG catalog from {hygCsvPath}...")
    with open(hygCsvPath, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            hipRaw = row.get("hip", "").strip()
            if not hipRaw:
                continue
            try:
                hip = int(hipRaw)
            except ValueError:
                continue

            ra  = float(row.get("ra",  0) or 0)
            dec = float(row.get("dec", 0) or 0)
            mag = float(row.get("mag", 99) or 99)

            hipToCoords[hip] = {"ra": ra, "dec": dec, "mag": mag}

            hdRaw = row.get("hd", "").strip()
            if hdRaw:
                try:
                    hdToHip[int(hdRaw)] = hip
                except ValueError:
                    pass

            proper = row.get("proper", "").strip()
            if proper:
                properToHip[proper.lower()] = hip

            bf = row.get("bf", "").strip()
            if bf:
                bayerToHip[bf.lower()] = hip
                bayerToHip[re.sub(r'\s+', '', bf).lower()] = hip
                bfStripped = re.sub(r'^\d+', '', bf).strip()
                if bfStripped != bf:
                    bayerToHip[bfStripped.lower()] = hip
                    bayerToHip[re.sub(r'\s+', '', bfStripped).lower()] = hip

            bayer = row.get("bayer", "").strip()
            con   = row.get("con",   "").strip()
            if bayer and con:
                key = f"{bayer} {con}".lower()
                bayerToHip[key] = hip
                bayerToHip[re.sub(r'\s+', '', key)] = hip

    print(f"  {len(hipToCoords)} HIP  |  {len(hdToHip)} HD  |  "
          f"{len(properToHip)} proper names  |  {len(bayerToHip)} Bayer keys")
    return hipToCoords, hdToHip, properToHip, bayerToHip


def buildBackgroundStars(hipToCoords, magnitudeLimit=6.5):
    stars = [
        {"hip": hip, "ra": coords["ra"], "dec": coords["dec"], "mag": coords["mag"]}
        for hip, coords in hipToCoords.items()
        if coords["mag"] <= magnitudeLimit
    ]
    stars.sort(key=lambda s: s["mag"], reverse=True)
    print(f"Background star field: {len(stars)} stars to magnitude {magnitudeLimit}")
    return stars


def resolveSimbadId(rawId, hipToCoords, hdToHip, properToHip, bayerToHip):
    token = rawId.strip()

    if re.match(r'^HIP\s*\d+$', token, re.IGNORECASE):
        try:
            return int(re.sub(r'\D', '', token))
        except ValueError:
            pass

    if re.match(r'^HD\s*\d+$', token, re.IGNORECASE):
        try:
            return hdToHip.get(int(re.sub(r'\D', '', token)))
        except ValueError:
            pass

    token = re.sub(r'^\*\s*', '', token).strip()

    if token.lower() in properToHip:
        return properToHip[token.lower()]

    parts = token.split()
    if not parts:
        return None

    greekRaw = parts[0].lower()

    componentMatch = re.match(r'^([a-zA-Z]+\.?)(\d+)([a-zA-Z]?)$', parts[0])
    if componentMatch:
        rawLetters  = componentMatch.group(1).lower().rstrip(".")
        superscript = componentMatch.group(2)
        normalized  = GREEK_ABBREV.get(rawLetters[:3], rawLetters)
        conPart     = " ".join(parts[1:])
        strippedNum = str(int(superscript))
        for prefix in [f"{normalized}{superscript}", f"{rawLetters}{superscript}",
                       f"{normalized}{strippedNum}", f"{rawLetters}{strippedNum}",
                       f"{normalized} {strippedNum}", f"{rawLetters} {strippedNum}"]:
            for key in [f"{prefix}{conPart}".lower(), f"{prefix} {conPart}".lower(),
                        f"{prefix}{conPart.replace(' ', '')}".lower()]:
                if key in bayerToHip:
                    return bayerToHip[key]

    normalized = GREEK_ABBREV.get(greekRaw[:3], greekRaw)

    lastPart  = parts[-1]
    nameParts = parts
    componentSuperscript = None
    if len(parts) >= 3 and re.match(r'^[A-Z]$', lastPart):
        nameParts = parts[:-1]
        componentSuperscript = str(ord(lastPart) - ord('A') + 1)

    conPart = " ".join(nameParts[1:])
    candidates = [
        f"{normalized} {conPart}".lower(),
        f"{greekRaw} {conPart}".lower(),
        " ".join(nameParts).lower(),
        re.sub(r'\s+', '', " ".join(nameParts)).lower(),
    ]
    if componentSuperscript:
        for prefix in [f"{normalized}{componentSuperscript}", f"{greekRaw}{componentSuperscript}",
                       f"{normalized} {componentSuperscript}", f"{greekRaw} {componentSuperscript}"]:
            candidates += [f"{prefix}{conPart}".lower(), f"{prefix} {conPart}".lower()]

    for bayerKey in candidates:
        result = bayerToHip.get(bayerKey)
        if result:
            return result

    for key in [token.lower(), re.sub(r'\s+', '', token).lower()]:
        if key in bayerToHip:
            return bayerToHip[key]
        if key in properToHip:
            return properToHip[key]

    return None


def extractConstellationName(con):
    for fieldName in ("names", "common_name"):
        field = con.get(fieldName)
        if not field:
            continue
        if isinstance(field, list):
            entry = field[0] if field else {}
        else:
            entry = field
        for lang in ("english", "native", "pronounce"):
            value = entry.get(lang, "")
            if value:
                return value
    return con.get("id", "?")


def buildConstellationsFromParsed(constellations, resolveStarId, diagnostics):
    constDetails = []
    for con in constellations:
        constName    = extractConstellationName(con)
        rawSemantics = con.get("semantics", [])
        semantics    = rawSemantics if isinstance(rawSemantics, list) else [rawSemantics]

        conStarHips = set()
        conEdges    = []

        for seg in con.get("lines", []):
            currentSubsegment = []
            for starId in seg:
                if starId in ("thin", "bold"):
                    continue
                diagnostics["attempted"] += 1
                hip = resolveStarId(starId)
                if hip:
                    currentSubsegment.append(hip)
                    conStarHips.add(hip)
                else:
                    diagnostics["unresolved"] += 1
                    if isinstance(starId, str):
                        diagnostics["unresolvedIds"].append(starId)
                    for i in range(len(currentSubsegment) - 1):
                        conEdges.append([currentSubsegment[i], currentSubsegment[i + 1]])
                    currentSubsegment = []
            for i in range(len(currentSubsegment) - 1):
                conEdges.append([currentSubsegment[i], currentSubsegment[i + 1]])

        constDetails.append({
            "name":      constName,
            "stars":     list(conStarHips),
            "edges":     conEdges[:MAX_EDGES_PER_CONSTELLATION],
            "id":        con.get("id", ""),
            "semantics": semantics,
        })

    return constDetails


def loadStarNamesFromStellarium(repoPath):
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
        objectId = parts[0]
        name     = parts[1]
        kind     = parts[3] if len(parts) > 3 else ""
        if objectId.startswith("HIP") and kind == "star":
            try:
                hip = int(objectId.replace("HIP", "").strip())
                if hip not in names:
                    names[hip] = name
            except ValueError:
                pass
    return names


def extractIntro(repoPath, cultureName):
    mdPath = os.path.join(repoPath, cultureName, "description.md")
    if not os.path.exists(mdPath):
        return ""
    lines    = open(mdPath, encoding="utf-8").readlines()
    inIntro  = False
    introLines = []
    for line in lines:
        stripped = line.strip()
        if stripped == "## Introduction":
            inIntro = True
            continue
        if inIntro:
            if stripped.startswith("##"):
                break
            if stripped:
                introLines.append(stripped)
                if len(introLines) >= 2:
                    break
    return " ".join(introLines)[:300]


def detectDoinabLayout(doinabPath):
    jsonSubdir = os.path.join(doinabPath, "json")
    if os.path.isdir(jsonSubdir):
        files = [f for f in os.listdir(jsonSubdir) if f.endswith(".json")]
        if files:
            print(f"  Detected doinab layout: flat json/ folder ({len(files)} files)")
            return "flat"

    cultureDirs = [
        d for d in os.listdir(doinabPath)
        if os.path.isdir(os.path.join(doinabPath, d))
        and not d.startswith(".")
        and os.path.exists(os.path.join(doinabPath, d, "index.json"))
    ]
    if cultureDirs:
        print(f"  Detected doinab layout: culture folders ({len(cultureDirs)} dirs with index.json)")
        return "folders"

    print("  WARN: Cannot detect doinab layout. "
          "Expected either a json/ subfolder or culture dirs containing index.json.")
    return None


def iterateDoinabFiles(doinabPath, layout):
    if layout == "flat":
        jsonSubdir = os.path.join(doinabPath, "json")
        for filename in sorted(os.listdir(jsonSubdir)):
            if filename.endswith(".json"):
                yield filename[:-5], os.path.join(jsonSubdir, filename)
    elif layout == "folders":
        for dirName in sorted(os.listdir(doinabPath)):
            fullPath  = os.path.join(doinabPath, dirName)
            indexPath = os.path.join(fullPath, "index.json")
            if os.path.isdir(fullPath) and not dirName.startswith(".") and os.path.exists(indexPath):
                yield dirName, indexPath


def parseStellariumCultures(stellariumPath, hipToCoords):
    if not os.path.isdir(stellariumPath):
        print(f"  WARN: Stellarium repo not found at '{stellariumPath}'")
        return {}

    starNames    = loadStarNamesFromStellarium(stellariumPath)
    cultureDirs  = sorted([
        d for d in os.listdir(stellariumPath)
        if os.path.isdir(os.path.join(stellariumPath, d))
        and not d.startswith(".")
        and d not in EXCLUDED_CULTURES
    ])

    cultures = {}

    for name in cultureDirs:
        indexPath = os.path.join(stellariumPath, name, "index.json")
        if not os.path.exists(indexPath):
            continue

        try:
            raw    = open(indexPath, encoding="utf-8").read()
            parsed = json.loads(stripJsonComments(raw))

            def resolveHip(starId):
                if isinstance(starId, int):
                    return starId if starId in hipToCoords else None
                return None

            diag = {"attempted": 0, "unresolved": 0, "unresolvedIds": []}
            constDetails = buildConstellationsFromParsed(
                parsed.get("constellations", []), resolveHip, diag
            )

            classification = parsed.get("classification", "unknown")
            if isinstance(classification, list):
                classification = ",".join(classification)

            lat, lon = CULTURE_COORDS.get(name, (0, 0))
            intro    = extractIntro(stellariumPath, name)

            starSet = set()
            for con in constDetails:
                starSet.update(con["stars"])
                for edge in con["edges"]:
                    starSet.update(edge)

            starsWithCoords = {
                str(hip): {
                    "ra":   hipToCoords[hip]["ra"],
                    "dec":  hipToCoords[hip]["dec"],
                    "mag":  hipToCoords[hip]["mag"],
                    "name": starNames.get(hip, ""),
                }
                for hip in starSet
                if hip in hipToCoords
            }

            totalEdges = sum(len(c["edges"]) for c in constDetails)
            cultures[name] = {
                "displayName":      CULTURE_DISPLAY_NAMES.get(name, name),
                "source":           "stellarium",
                "region":           parsed.get("region", "Unknown"),
                "classification":   classification,
                "lat":              lat,
                "lon":              lon,
                "period":           "",
                "place":            "",
                "phylogeny":        parsed.get("region", ""),
                "licence":          "",
                "sourceRefs":       [],
                "astronomy":        intro,
                "intro":            intro,
                "stars":            starsWithCoords,
                "constellations":   constDetails,
                "numConstellations": len(constDetails),
            }

            unresolvedRate = f"{diag['unresolved']}/{diag['attempted']}" if diag["attempted"] else "n/a"
            print(f"  STELL  {name:40s}  {len(starsWithCoords):4d} stars  "
                  f"{totalEdges:4d} edges  {len(constDetails):3d} consts  "
                  f"unresolved: {unresolvedRate}")

        except Exception as error:
            import traceback
            print(f"  ERR {name}: {error}")
            traceback.print_exc()

    return cultures


def parseDoinabCultures(doinabPath, hipToCoords, hdToHip, properToHip, bayerToHip):
    if not os.path.isdir(doinabPath):
        print(f"  WARN: doinab repo not found at '{doinabPath}'")
        return {}

    layout = detectDoinabLayout(doinabPath)
    if layout is None:
        return {}

    cultures = {}

    for name, indexPath in iterateDoinabFiles(doinabPath, layout):
        try:
            raw    = open(indexPath, encoding="utf-8").read()
            parsed = json.loads(stripJsonComments(raw))

            def resolveSimbad(starId):
                if isinstance(starId, int):
                    return starId if starId in hipToCoords else None
                if isinstance(starId, str):
                    return resolveSimbadId(
                        starId, hipToCoords, hdToHip, properToHip, bayerToHip
                    )
                return None

            diag = {"attempted": 0, "unresolved": 0, "unresolvedIds": []}
            constDetails = buildConstellationsFromParsed(
                parsed.get("constellations", []), resolveSimbad, diag
            )

            classification = parsed.get("classification", "unknown")
            if isinstance(classification, list):
                classification = ",".join(classification)

            starSet = set()
            for con in constDetails:
                starSet.update(con["stars"])
                for edge in con["edges"]:
                    starSet.update(edge)

            starsWithCoords = {
                str(hip): {
                    "ra":   hipToCoords[hip]["ra"],
                    "dec":  hipToCoords[hip]["dec"],
                    "mag":  hipToCoords[hip]["mag"],
                    "name": "",
                }
                for hip in starSet
                if hip in hipToCoords
            }

            totalEdges    = sum(len(c["edges"]) for c in constDetails)
            unresolvedRate = f"{diag['unresolved']}/{diag['attempted']}" if diag["attempted"] else "n/a"
            uniqueUnresolved = sorted(set(diag["unresolvedIds"]))

            sourceRefs = parsed.get("source", [])
            if isinstance(sourceRefs, str):
                sourceRefs = [sourceRefs]

            astronomyText = parsed.get("astronomy", "")
            cultureText   = parsed.get("culture",   "")

            cultures[f"doinab_{name}"] = {
                "displayName":      name.replace("_", " ").title() + " ✦",
                "source":           "doinab",
                "region":           parsed.get("region", "Unknown"),
                "classification":   classification,
                "lat":              0,
                "lon":              0,
                "period":           parsed.get("period",    ""),
                "place":            parsed.get("place",     ""),
                "phylogeny":        parsed.get("phylogeny", ""),
                "licence":          parsed.get("licence",   ""),
                "sourceRefs":       sourceRefs,
                "astronomy":        astronomyText[:500] if astronomyText else "",
                "intro":            cultureText[:300]   if cultureText   else "",
                "stars":            starsWithCoords,
                "constellations":   constDetails,
                "numConstellations": len(constDetails),
                "diagnostics": {
                    "attempted":      diag["attempted"],
                    "unresolved":     diag["unresolved"],
                    "unresolvedIds":  uniqueUnresolved,
                },
            }

            warnFlag = " ⚠" if diag["unresolved"] > 0 else ""
            print(f"  DOINAB {name:40s}  {len(starsWithCoords):4d} stars  "
                  f"{totalEdges:4d} edges  {len(constDetails):3d} consts  "
                  f"unresolved: {unresolvedRate}{warnFlag}")
            if uniqueUnresolved:
                for uid in uniqueUnresolved[:8]:
                    print(f"           ↳ unresolved: {uid}")
                if len(uniqueUnresolved) > 8:
                    print(f"           ↳ ... and {len(uniqueUnresolved) - 8} more")

        except Exception as error:
            import traceback
            print(f"  ERR doinab/{name}: {error}")
            traceback.print_exc()

    return cultures


def runExtraction(stellariumPath, doinabPath, hygPath, outputPath):
    hipToCoords, hdToHip, properToHip, bayerToHip = buildHygLookups(hygPath)

    print(f"\nParsing Stellarium cultures from: {stellariumPath}")
    stellariumCultures = parseStellariumCultures(stellariumPath, hipToCoords)

    print(f"\nParsing doinab cultures from: {doinabPath}")
    doinabCultures = parseDoinabCultures(
        doinabPath, hipToCoords, hdToHip, properToHip, bayerToHip
    )

    allCultures = {**stellariumCultures, **doinabCultures}
    print(f"\nTotal: {len(allCultures)} cultures  "
          f"({len(stellariumCultures)} Stellarium + {len(doinabCultures)} doinab/Bucur)")

    doinabWithIssues = [
        (k, v) for k, v in doinabCultures.items()
        if v.get("diagnostics", {}).get("unresolved", 0) > 0
    ]
    if doinabWithIssues:
        print(f"\n{'─'*72}")
        print(f"  UNRESOLVED STAR DIAGNOSTICS ({len(doinabWithIssues)} Bucur cultures affected)")
        print(f"{'─'*72}")
        totalAttempted  = sum(v["diagnostics"]["attempted"]  for _, v in doinabCultures.items() if "diagnostics" in v)
        totalUnresolved = sum(v["diagnostics"]["unresolved"] for _, v in doinabCultures.items() if "diagnostics" in v)
        for key, culture in sorted(doinabWithIssues, key=lambda x: -x[1]["diagnostics"]["unresolved"]):
            diag = culture["diagnostics"]
            pct  = 100 * diag["unresolved"] / diag["attempted"] if diag["attempted"] else 0
            print(f"  {culture['displayName']:45s}  {diag['unresolved']:3d}/{diag['attempted']:3d}  ({pct:.0f}%)")
        print(f"{'─'*72}")
        pctTotal = 100 * totalUnresolved / totalAttempted if totalAttempted else 0
        print(f"  {'TOTAL':45s}  {totalUnresolved:3d}/{totalAttempted:3d}  ({pctTotal:.1f}%)")
        print(f"{'─'*72}\n")

    backgroundStars = buildBackgroundStars(hipToCoords)

    payload = {
        "cultures":        allCultures,
        "displayNames":    {k: v["displayName"] for k, v in allCultures.items()},
        "backgroundStars": backgroundStars,
    }

    outDir = os.path.dirname(outputPath)
    if outDir:
        os.makedirs(outDir, exist_ok=True)

    with open(outputPath, "w", encoding="utf-8") as f:
        json.dump(payload, f)

    kilobytes = os.path.getsize(outputPath) / 1024
    print(f"Saved → {outputPath}  ({kilobytes:.1f} KB)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stellarium", default="./stellarium-skycultures")
    ap.add_argument("--doinab",     default="./constellation-lines")
    ap.add_argument("--hyg",        default="./HYG-Database")
    ap.add_argument("--out",        default="./data/sky_data.json")
    args = ap.parse_args()
    runExtraction(args.stellarium, args.doinab, args.hyg, args.out)
