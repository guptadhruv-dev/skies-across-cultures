import json
import os
import re
import argparse

EXCLUDED_CULTURES = {"western_SnT", "western_hlad", "western_rey", "chinese_contemporary", "kamilaroi"}

CULTURE_DISPLAY_NAMES = {
    "anutan": "Anutan",
    "arabic_al-sufi": "Arabic (Al-Sufi)",
    "arabic_ancient": "Arabic (Ancient)",
    "arabic_arabian_peninsula": "Arabic (Arabian Peninsula)",
    "arabic_lunar_stations": "Arabic (Lunar Stations)",
    "aztec": "Aztec",
    "belarusian": "Belarusian",
    "blackfoot": "Blackfoot",
    "boorong": "Boorong",
    "bugis": "Bugis",
    "chinese": "Chinese",
    "egyptian": "Egyptian",
    "hawaiian_starlines": "Hawaiian",
    "indian": "Indian",
    "inuit": "Inuit",
    "japanese_moon_stations": "Japanese",
    "korean": "Korean",
    "lokono": "Lokono",
    "macedonian": "Macedonian",
    "mandar": "Mandar",
    "maori": "Māori",
    "mongolian": "Mongolian",
    "navajo": "Navajo",
    "norse": "Norse",
    "northern_andes": "Northern Andes",
    "romanian": "Romanian",
    "ruelle": "Ruelle",
    "sami": "Sámi",
    "sardinian": "Sardinian",
    "siberian": "Siberian",
    "tongan": "Tongan",
    "tukano": "Tukano",
    "tupi": "Tupí",
    "western": "Western",
}

MAX_EDGES_PER_CULTURE = 600


def stripJsonComments(rawText):
    return re.sub(r'#[^\n]*', '', rawText)


def diceCoefficient(starSetA, starSetB):
    combinedSize = len(starSetA) + len(starSetB)
    if combinedSize == 0:
        return 0.0
    return round((2 * len(starSetA & starSetB)) / combinedSize, 4)


def extractCultureData(repoPath):
    if not os.path.isdir(repoPath):
        print(f"ERROR: Repo folder not found at '{repoPath}'")
        print("Clone it first: git clone https://github.com/Stellarium/stellarium-skycultures")
        return None

    cultureDirectories = sorted([
        directory for directory in os.listdir(repoPath)
        if os.path.isdir(os.path.join(repoPath, directory))
        and not directory.startswith('.')
        and directory not in EXCLUDED_CULTURES
    ])

    print(f"Found {len(cultureDirectories)} culture folders (after exclusions)\n")

    cultureGraph = {}

    for cultureName in cultureDirectories:
        indexFilePath = os.path.join(repoPath, cultureName, "index.json")
        if not os.path.exists(indexFilePath):
            print(f"  SKIP {cultureName}: no index.json")
            continue

        try:
            rawContent = open(indexFilePath, encoding="utf-8").read()
            parsedData = json.loads(stripJsonComments(rawContent))
            constellations = parsedData.get("constellations", [])
            starSet = set()
            edgeList = []

            for constellation in constellations:
                for segment in constellation.get("lines", []):
                    starIds = [point for point in segment if isinstance(point, int)]
                    for starId in starIds:
                        starSet.add(starId)
                    for segmentIndex in range(len(starIds) - 1):
                        edgeList.append([starIds[segmentIndex], starIds[segmentIndex + 1]])

            cultureGraph[cultureName] = {
                "stars": list(starSet),
                "edges": edgeList[:MAX_EDGES_PER_CULTURE],
                "num_constellations": len(constellations),
                "region": parsedData.get("region", "Unknown"),
            }

            print(f"  OK  {cultureName:30s}  {len(starSet):4d} stars  {len(edgeList):4d} edges  {len(constellations):3d} constellations")

        except Exception as error:
            print(f"  ERR {cultureName}: {error}")

    return cultureGraph


def buildSimilarityMatrix(cultureGraph, cultureList):
    starSetsByCulture = {
        cultureName: set(cultureGraph[cultureName]["stars"])
        for cultureName in cultureList
    }

    return {
        cultureA: {
            cultureB: diceCoefficient(starSetsByCulture[cultureA], starSetsByCulture[cultureB])
            for cultureB in cultureList
        }
        for cultureA in cultureList
    }


def runExtraction(repoPath, outputPath):
    cultureGraph = extractCultureData(repoPath)
    if cultureGraph is None:
        return

    cultureList = sorted(cultureGraph.keys())

    print(f"\nComputing {len(cultureList)}x{len(cultureList)} Dice similarity matrix...")

    similarityMatrix = buildSimilarityMatrix(cultureGraph, cultureList)

    payload = {
        "cultures": cultureList,
        "names": CULTURE_DISPLAY_NAMES,
        "matrix": similarityMatrix,
        "graph": cultureGraph,
    }

    outputDirectory = os.path.dirname(outputPath)
    if outputDirectory:
        os.makedirs(outputDirectory, exist_ok=True)

    with open(outputPath, "w", encoding="utf-8") as outputFile:
        json.dump(payload, outputFile)

    fileSizeKb = os.path.getsize(outputPath) / 1024
    print(f"\nSaved {len(cultureList)} cultures → {outputPath}  ({fileSizeKb:.1f} KB)")


if __name__ == "__main__":
    argumentParser = argparse.ArgumentParser()
    argumentParser.add_argument("--repo", default="./stellarium-skycultures")
    argumentParser.add_argument("--out",  default="./data/viz_data.json")
    parsedArguments = argumentParser.parse_args()
    runExtraction(parsedArguments.repo, parsedArguments.out)
