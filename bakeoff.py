# ai-generated: 100% - ChatGPT implemented the published CI-SPEC.md P-14 to P-23 rules; I verified it against the course practice set.
"""Scanner SARIF + labels -> per-tool confusion matrix for Lab 5."""

from __future__ import annotations

import argparse
import json
import re
import sys
from urllib.parse import unquote


CLASS_CWES = {
    "secret": {259, 260, 321, 798},
    "injection": {74, 77, 78, 79, 80, 88, 89, 90, 91, 94, 95, 96, 611, 776, 917, 943, 1336},
    "deserialization": {502},
    "weak-crypto": {261, 326, 327, 328, 330, 331, 338, 759, 760, 916},
    "insecure-transport": {295, 297, 319, 322, 757},
    "path-traversal": {22, 23, 35, 36, 73},
    "ssrf": {918},
    "vulnerable-dependency": {937, 1035, 1104, 1395},
    "misconfiguration": {16, 215, 250, 489, 668, 732, 1188},
    "access-control": {284, 285, 639, 862, 863},
}

SEMGREP_NAMES = {
    "semgrep",
    "semgrep oss",
    "semgrep ce",
    "semgrep community edition",
    "semgrep pro",
}

CWE_RE = re.compile(r"(?<![A-Za-z0-9])CWE-([0-9]+)", re.IGNORECASE)
TOKEN_RE = re.compile(r"[A-Za-z0-9._-]+")
PEP503_RE = re.compile(r"[-_.]+")


def entries(value):
    return value if isinstance(value, list) else []


def obj(value):
    return value if isinstance(value, dict) else {}


def string_tags(value):
    props = obj(value.get("properties"))
    return [x for x in entries(props.get("tags")) if isinstance(x, str)]


def tool_id(run):
    driver = obj(obj(run.get("tool")).get("driver"))
    name = driver.get("name")

    if not isinstance(name, str):
        return "unknown"

    name = name.strip()
    low = name.lower()

    if low in {"trivy", "grype", "osv-scanner", "gitleaks"}:
        return low

    if low in SEMGREP_NAMES:
        return "semgrep"

    normalized = re.sub(r"[^a-z0-9]+", "-", low).strip("-")
    return normalized or "unknown"


def suppression_is_empty(value):
    if value is None:
        return True

    if value is False or value == 0 or value == "":
        return True

    if isinstance(value, (list, dict)) and not value:
        return True

    return False


def set_file(uri, root):
    path = unquote(uri)

    if path[:7].lower() == "file://":
        path = path[7:]

    if path.startswith("./"):
        path = path[2:]

    parts = path.split("/")
    indices = [i for i, part in enumerate(parts) if part == root]

    if not indices:
        return None

    return "/".join(parts[indices[-1]:])


def result_lines(location):
    physical = obj(location.get("physicalLocation"))
    region = obj(physical.get("region"))

    start = region.get("startLine")

    if type(start) is not int or start < 1:
        return None, None

    end = region.get("endLine")

    if type(end) is not int:
        end = start

    if end < start:
        end = start

    return start, end


def first_rule(run, result):
    driver = obj(obj(run.get("tool")).get("driver"))
    rule_id = result.get("ruleId")

    if rule_id is None:
        return None

    for rule in entries(driver.get("rules")):
        if (
            isinstance(rule, dict)
            and rule.get("id") is not None
            and rule.get("id") == rule_id
        ):
            return rule

    return None


def result_classes(tool, run, result):
    props = obj(result.get("properties"))
    explicit = props.get("class")

    if isinstance(explicit, str) and explicit in CLASS_CWES:
        return {explicit}

    rule = first_rule(run, result)
    rule_tags = string_tags(rule) if rule is not None else []

    if tool == "gitleaks":
        return {"secret"}

    if tool in {"grype", "osv-scanner"}:
        return {"vulnerable-dependency"}

    if tool == "trivy":
        classes = set()

        for tag in rule_tags:
            low = tag.lower()

            if low == "vulnerability":
                classes.add("vulnerable-dependency")
            elif low == "secret":
                classes.add("secret")
            elif low == "misconfiguration":
                classes.add("misconfiguration")

        if classes:
            return classes

    tags = string_tags(result) + rule_tags
    cwes = set()

    for tag in tags:
        for match in CWE_RE.finditer(tag):
            cwes.add(int(match.group(1)))

    classes = {
        class_name
        for class_name, numbers in CLASS_CWES.items()
        if numbers.intersection(cwes)
    }

    return classes or {"other"}


def normalize_package(value):
    return PEP503_RE.sub("-", value.lower())


def message_names_package(result, package):
    message = obj(result.get("message"))
    text = message.get("text")

    if not isinstance(text, str):
        return False

    wanted = normalize_package(package)

    for match in TOKEN_RE.finditer(text):
        token = match.group(0).strip("._-")

        if token and normalize_package(token) == wanted:
            return True

    return False


def matches(defect, result_info):
    if result_info["file"] != defect.get("file"):
        return False

    defect_class = defect.get("class")

    if defect_class not in result_info["classes"]:
        return False

    if defect_class == "vulnerable-dependency":
        package = defect.get("package")

        return (
            isinstance(package, str)
            and message_names_package(result_info["result"], package)
        )

    start = result_info["start"]
    end = result_info["end"]

    if start is None:
        return False

    return (
        start <= defect.get("end_line")
        and defect.get("start_line") <= end
    )


def score(numerator, denominator):
    if denominator == 0:
        return None

    return round(numerator / denominator, 4)


def confusion_matrix(labels, sarif_documents):
    root = labels["set"]
    defects = labels["defects"]

    by_tool = {}

    for document in sarif_documents:
        for run in entries(obj(document).get("runs")):
            if not isinstance(run, dict):
                continue

            tool = tool_id(run)
            by_tool.setdefault(tool, [])

            for result in entries(run.get("results")):
                if not isinstance(result, dict):
                    continue

                kind = result.get("kind")

                if kind is not None and kind != "fail":
                    continue

                if not suppression_is_empty(result.get("suppressions")):
                    continue

                locations = entries(result.get("locations"))

                if not locations:
                    continue

                first_location = locations[0]

                if not isinstance(first_location, dict):
                    continue

                physical = obj(first_location.get("physicalLocation"))
                artifact = obj(physical.get("artifactLocation"))
                uri = artifact.get("uri")

                if not isinstance(uri, str) or uri == "":
                    continue

                file_name = set_file(uri, root)

                if file_name is None:
                    continue

                start, end = result_lines(first_location)

                rule_id = (
                    result.get("ruleId")
                    if isinstance(result.get("ruleId"), str)
                    else None
                )

                by_tool[tool].append(
                    {
                        "result": result,
                        "file": file_name,
                        "start": start,
                        "end": end,
                        "rule_id": rule_id,
                        "classes": result_classes(tool, run, result),
                    }
                )

    tools = {}

    for tool in sorted(by_tool):
        results = by_tool[tool]

        matched_defects = set()
        unmatched_results = []

        for info in results:
            matched_here = False

            for index, defect in enumerate(defects):
                if matches(defect, info):
                    matched_defects.add(index)
                    matched_here = True

            if not matched_here:
                unmatched_results.append(info)

        fp_keys = {
            (
                info["rule_id"],
                info["file"],
                info["start"],
                info["end"],
            )
            for info in unmatched_results
        }

        tp = len(matched_defects)
        fp = len(fp_keys)
        fn = len(defects) - tp

        tools[tool] = {
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "precision": score(tp, tp + fp),
            "recall": score(tp, tp + fn),
            "f1": score(2 * tp, 2 * tp + fp + fn),
        }

    return {
        "set": root,
        "defects": len(defects),
        "tools": tools,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="per-tool confusion matrix of SARIF against labels"
    )

    parser.add_argument("--labels", required=True)
    parser.add_argument("sarif", nargs="+")

    args = parser.parse_args(argv)

    with open(args.labels, encoding="utf-8") as fh:
        labels = json.load(fh)

    documents = []

    for path in args.sarif:
        with open(path, encoding="utf-8") as fh:
            documents.append(json.load(fh))

    json.dump(
        confusion_matrix(labels, documents),
        sys.stdout,
        indent=2,
    )

    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
