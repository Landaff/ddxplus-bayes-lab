"""Fit a discrete Bayesian network and score the supplied DDXPlus test split."""
import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

import numpy as np

TOKEN = re.compile(r"'(E_\d+)'")
CSV_FIELDS = ("PATHOLOGY", "EVIDENCES", "INITIAL_EVIDENCE")
LABELS = {"GERD": "胃食管反流病（GERD）"}
QUESTIONS = {
    "E_53": "有与本次就诊原因相关的疼痛",
    "E_70": "与同身高人群相比明显超重",
    "E_78": "过量饮酒或酒精依赖",
    "E_98": "有食管裂孔疝",
    "E_140": "近期有黑便",
    "E_167": "怀疑怀孕或目前怀孕",
    "E_173": "由胃部向喉咙上行的烧灼感",
    "E_201": "咳嗽",
    "E_217": "平躺时症状加重且坐起后缓解",
}


def patients(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for number, row in enumerate(csv.DictReader(stream), 2):
            disease, raw, initial = (row[key] for key in CSV_FIELDS)
            yield number, disease, TOKEN.findall(raw), initial


def posterior(priors, cpt, evidence):
    scores = np.log(priors)
    for column, observed in evidence:
        prob = cpt[:, column]
        scores += np.log(prob if observed else 1 - prob)
    weights = np.exp(scores - scores.max())
    return weights / weights.sum()


def evaluate(path, diseases, indexes, priors, cpt):
    total = top1 = top3 = 0
    batch = []
    base = np.log(priors) + np.log1p(-cpt).sum(axis=1)
    delta = (np.log(cpt) - np.log1p(-cpt)).T

    def score(rows):
        matrix = np.zeros((len(rows), len(indexes)))
        truth = np.empty(len(rows), dtype=int)
        for i, (label, evidence) in enumerate(rows):
            truth[i] = diseases[label]
            matrix[i, [indexes[key] for key in evidence if key in indexes]] = 1
        ranked = np.argsort(-(matrix @ delta + base), axis=1, kind="stable")
        return int((ranked[:, 0] == truth).sum()), int((ranked[:, :3] == truth[:, None]).any(axis=1).sum())

    case = None
    for line, label, evidence, initial in patients(path):
        if case is None and label == "GERD" and initial in evidence and initial in indexes:
            steps = [initial] + [key for key in dict.fromkeys(evidence) if key != initial and key in indexes]
            case = {"line": line, "truth": label, "steps": steps}
        batch.append((label, evidence))
        total += 1
        if len(batch) == 4096:
            hits1, hits3 = score(batch)
            top1 += hits1
            top3 += hits3
            batch.clear()
    hits1, hits3 = score(batch)
    return {"count": total, "top1": top1 + hits1, "top3": top3 + hits3}, case


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path, help="Directory containing train.csv, test.csv and release_evidences.json")
    args = parser.parse_args()
    metadata = json.loads((args.data / "release_evidences.json").read_text(encoding="utf-8"))
    keys = sorted((key for key in metadata if metadata[key]["data_type"] == "B"), key=lambda key: int(key[2:]))
    indexes = {key: i for i, key in enumerate(keys)}
    counts = Counter()
    positive = Counter()
    for _, disease, evidence, _ in patients(args.data / "train.csv"):
        counts[disease] += 1
        positive.update((disease, key) for key in set(evidence) if key in indexes)
    names = sorted(counts)
    sizes = np.array([counts[disease] for disease in names])
    priors = (sizes + 1) / (sizes.sum() + len(names))
    cpt = np.array([[positive[disease, key] + 1 for key in keys] for disease in names]) / (sizes[:, None] + 2)
    metrics, case = evaluate(args.data / "test.csv", {name: i for i, name in enumerate(names)}, indexes, priors, cpt)
    if case is None:
        raise ValueError("No reproducible GERD case was found in the test split")
    stages = []
    observed = []
    for key in [None, *case["steps"]]:
        if key:
            observed.append((indexes[key], True))
        ranked = posterior(priors, cpt, observed)
        stages.append({"evidence": key, "truthProbability": float(ranked[names.index(case["truth"])]),
                       "top3": [[names[i], float(ranked[i])] for i in np.argsort(-ranked, kind="stable")[:3]]})
    model = {"train": int(sizes.sum()), "metrics": metrics, "case": case,
             "features": [{"id": key, "label": QUESTIONS.get(key, metadata[key]["question_en"])} for key in keys],
             "diseases": [{"id": name, "label": LABELS.get(name, name)} for name in names],
             "priors": priors.tolist(), "cpt": cpt.tolist()}
    output = Path(__file__).resolve().parent
    (output / "model-data.js").write_text("globalThis.DDX_MODEL = " + json.dumps(model, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    (output / "results.json").write_text(json.dumps({"train": model["train"], "diseases": len(names), "features": len(keys),
                                                      "metrics": metrics, "case": case, "stages": stages}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Train: {sizes.sum():,}; test: {metrics}; features: {len(keys)}; diseases: {len(names)}")


if __name__ == "__main__":
    main()
