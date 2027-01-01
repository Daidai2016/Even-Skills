"""Offline reference calculations, protocol checks and skill structure. No model calls."""
from fractions import Fraction as F
import json
from pathlib import Path
import re
import sys
import unittest

HERE = Path(__file__).resolve().parent
SKILL = HERE.parents[3] / "AI_Skills" / "large-format-preflight"
CASES = json.loads((HERE / "cases.json").read_text("utf8"))
REPORTS = json.loads((HERE / "reports.json").read_text("utf8"))
UNITS = {"mm": 1, "cm": 10, "m": 1000}
HEADER = "index\tname\twidth\theight\tactualW\tactualH"


def positive(value):
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", str(value)) or F(str(value)) <= 0:
        raise ValueError("positive decimal required")
    return F(str(value))


def factor(scale):
    if scale == "?":
        return None
    a, b = scale.split(":")
    return positive(b) / positive(a)


def name_of(raw):
    def decode(match):
        s = match[1]
        return chr(int(s[1:], 16)) if s.startswith("u") else {"\\": "\\", "t": "\t", "n": "\n", "r": "\r"}[s]
    if not re.fullmatch(r"(?:[^\\\x00-\x1f\u2028\u2029]|\\(?:[\\trn]|u[0-9a-fA-F]{4}))*", raw):
        raise ValueError("escape")
    return re.sub(r"\\(u[0-9a-fA-F]{4}|[\\trn])", decode, raw)


def parse(text):
    """Reference reader. Metadata is local to a single report."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").removesuffix("\n").split("\n")
    if len(lines) < 6 or lines[0] != "ARTBOARD-AUDIT/1" or lines[4] != HEADER:
        raise ValueError("version or columns")
    if not all(line.startswith(key + "=") for line, key in zip(lines[1:4], ("unit", "scale", "count"))):
        raise ValueError("metadata")
    unit, scale, count = [line.split("=", 1)[1] for line in lines[1:4]]
    if unit not in UNITS or count != str(len(lines) - 5):
        raise ValueError("metadata")
    ratio = factor(scale)
    result = []
    last = 0
    for line in lines[5:]:
        idx, raw, w, h, aw, ah = line.split("\t")
        if not re.fullmatch(r"[1-9][0-9]*", idx) or int(idx) <= last:
            raise ValueError("index")
        last = int(idx)
        for value in (w, h, aw, ah):
            if value != "?" and (len(value.partition(".")[2]) > 6 or not positive(value)):
                raise ValueError("precision")
        if (w == "?") != (h == "?"):
            raise ValueError("design pair")
        if ratio is None or w == "?":
            if aw != "?" or ah != "?":
                raise ValueError("unsupported claim")
            actual = None
        else:
            for design, final in ((w, aw), (h, ah)):
                if abs(positive(design) * ratio - positive(final)) > (1 + ratio) / 2000000:
                    raise ValueError("inconsistent dimensions")
            actual = (positive(aw) * UNITS[unit], positive(ah) * UNITS[unit])
        result.append((last, name_of(raw), actual))
    return result


def check_size(row):
    title, w, h, unit, scale, target_w, target_h, tolerance, expected = row
    if tolerance is not None and not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", str(tolerance)):
        raise ValueError("nonnegative tolerance required")
    multiplier = factor(scale)
    status = "UNKNOWN"
    if multiplier is not None:
        delta = [positive(v) * UNITS[unit] * multiplier - positive(goal)
                 for v, goal in ((w, target_w), (h, target_h))]
        if tolerance is not None or not any(delta):
            status = "PASS" if max(map(abs, delta)) <= F(str(tolerance or 0)) else "FAIL"
    return status, expected


def check_ppi(row):
    title, x, y, w, h, minimum, ex, ey, expected = row
    limit = positive(minimum) if minimum is not None else None
    values = [positive(px) * F("25.4") / positive(mm) if px is not None and mm is not None else None
              for px, mm in ((x, w), (y, h))]
    reference = [positive(value) if value is not None else None for value in (ex, ey)]
    status = "UNKNOWN"
    if limit is not None:
        if any(v is not None and v < limit for v in values):
            status = "FAIL"
        elif None not in values:
            status = "PASS"
    return (values, status), (reference, expected)


class Preflight(unittest.TestCase):
    def test_skill_layout(self):
        entry = (SKILL / "SKILL.md").read_text("utf8")
        ui = (SKILL / "agents/openai.yaml").read_text("utf8")
        self.assertTrue(entry.startswith("---\nname: large-format-preflight\ndescription: "))
        self.assertIn("allow_implicit_invocation: false", ui)
        self.assertIn("$large-format-preflight", ui)
        refs = re.findall(r"\]\((references/[\w-]+\.md)\)", entry)
        self.assertEqual(len(refs), 4)
        self.assertEqual({SKILL / p for p in refs}, set((SKILL / "references").glob("*.md")))
        for p in refs:
            self.assertTrue((SKILL / p).is_file())

    def test_examples_from_references(self):
        refs = SKILL / "references"
        sample = (refs / "size-and-scale.md").read_text("utf8").split("```text\n")[1].split("\n```")[0]
        self.assertEqual(parse(sample), [(2, "左展板", (800, 2000))])
        report = (refs / "report-template.md").read_text("utf8")
        self.assertEqual(len(re.findall(r"^## [1-5]\.", report, re.M)), 5)
        self.assertTrue(all(state in report for state in ("PASS", "WARN", "FAIL", "UNKNOWN")))
        self.assertIn("−100 mm", report)
        resolution = (refs / "resolution.md").read_text("utf8")
        self.assertIn("3600 × 1800 px", resolution)
        self.assertEqual([int(F(n) * 72 / F("25.4")) for n in (1270, 635)], [3600, 1800])

    def test_input_only_manual_cases(self):
        self.assertGreaterEqual(len(CASES["manual"]), 6)
        for prompt, expected, notes in CASES["manual"]:
            self.assertTrue(prompt and notes and expected in ("PASS", "FAIL", "WARN", "UNKNOWN"))

    def test_delivery_rules(self):
        entry = (SKILL / "SKILL.md").read_text("utf8")
        refs = SKILL / "references"
        template = (refs / "report-template.md").read_text("utf8")
        checklist = (refs / "production-checklist.md").read_text("utf8")
        self.assertIn("v0.1.1", entry)
        for label in ("成品尺寸", "制作比例", "尺寸容差", "出血要求", "颜色模式", "目标 ICC",
                      "ICC 嵌入要求", "最低有效 PPI", "字体处理要求", "链接及嵌入要求", "输出格式及供应商要求"):
            self.assertIn(label, entry)
            self.assertIn("| " + label + " |", template)
        for label in ("颜色模式", "目标 ICC", "ICC 嵌入要求"):
            self.assertIn("| " + label + " |", checklist)
        for phrase in ("不主动试算", "不参与对单", "版式比例不能推定位图放大倍数",
                       "设计放置有效 PPI", "像素未变", "禁止自动纠正数值"):
            self.assertIn(phrase, entry)
        for phrase in ("位图实际放大倍数", "像素未变", "不得再次换算"):
            self.assertIn(phrase, (refs / "resolution.md").read_text("utf8"))
        for phrase in ("不主动试算", "禁止擅自乘除系数", "宿主画布倍率"):
            self.assertIn(phrase, (refs / "size-and-scale.md").read_text("utf8"))

    def test_regression_prompts_and_reference_data(self):
        # Validate the fixtures, not a model's adherence to the instructions.
        rows = CASES["regression"]
        required = {f"{group}-{i}" for group, count in
                    (("ppi", 4), ("icc", 3), ("scale", 2), ("units", 2), ("complete", 1))
                    for i in range(1, count + 1)}
        self.assertEqual({row[0] for row in rows}, required)
        self.assertEqual(len(rows), len(required))
        for key, prompt, status, rubric in rows:
            self.assertTrue(prompt.strip() and rubric.strip())
            self.assertIn(status, ("PASS", "FAIL", "WARN", "UNKNOWN"))
            if key.startswith("units-"):
                report = prompt[prompt.index("ARTBOARD-AUDIT/1"):]
                [(idx, name, actual)] = parse(report)
                ratio = 1000 if key == "units-1" else 100
                self.assertEqual(tuple(n * ratio for n in actual), (800, 2000))
                self.assertEqual(status, "WARN")
                self.assertIn("画布倍率", rubric)
            if key.startswith("icc-"):
                self.assertIn("嵌入", rubric)
                self.assertEqual(status, "UNKNOWN")

    def test_bitmap_reference_answers(self):
        cases = {key: (prompt, status, rubric) for key, prompt, status, rubric in CASES["regression"]}
        for key in ("ppi-1", "ppi-2", "ppi-4"):
            self.assertEqual(cases[key][1], "UNKNOWN")
        prompt, status, rubric = cases["ppi-3"]
        # Check the rubric against the image's own two factors, independent of layout scale.
        values = re.findall(r"([0-9]+) (?:PPI|倍)", prompt)
        start, horizontal, vertical, minimum = map(positive, values)
        self.assertIn("像素未变", prompt)
        x, y = start / horizontal, start / vertical
        self.assertGreaterEqual(x, minimum)
        self.assertLess(y, minimum)
        self.assertEqual(status, "FAIL")
        self.assertIn(f"水平 {x} PPI，垂直 {y} PPI，仅纵轴低 {minimum - y} PPI", rubric)
        prompt, status, rubric = cases["complete-1"]
        effective, minimum = map(positive, re.findall(r"([0-9]+) PPI", prompt))
        self.assertGreaterEqual(effective, minimum)
        self.assertEqual(status, "PASS")
        self.assertIn("不再次", rubric)

    def test_unknown_scale_reference_answers(self):
        cases = {key: (status, rubric) for key, _, status, rubric in CASES["regression"]}
        for key in ("scale-1", "scale-2"):
            self.assertEqual(cases[key][0], "UNKNOWN")
        self.assertIn("不推定或主动试算", cases["scale-1"][1])
        self.assertIn("不把它用于正式对单", cases["scale-2"][1])

    def test_reject_negative_tolerance(self):
        row = CASES["size"][0].copy()
        row[7] = -1
        with self.assertRaises(ValueError):
            check_size(row)

    def test_reject_nonpositive_resolution_inputs(self):
        for index in (1, 2, 3, 4, 5):
            for value in (0, -1):
                row = CASES["ppi"][0].copy()
                row[index] = value
                with self.subTest(index=index, value=value), self.assertRaises(ValueError):
                    check_ppi(row)

    def test_one_known_failure_with_missing_axis(self):
        actual, expected = check_ppi(["partial", None, 1500, 1270, 635, 72, None, 60, "FAIL"])
        self.assertEqual(actual, expected)

    def test_invalid_names(self):
        for name in (r"\u00\\ab", "X\x00Y", "X\u2028Y", "X\\"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                parse(REPORTS[0]["tsv"].replace("主背景", name))
        self.assertEqual(name_of(r"\\u00\\ab"), r"\u00\ab")

    def test_control_characters_and_newlines(self):
        self.assertEqual(name_of(r"\u2028\\n"), "\u2028\\n")
        text = REPORTS[0]["tsv"]
        for newline in ("\r\n", "\r"):
            self.assertEqual(parse(text), parse(text.replace("\n", newline) + newline))


def add_case(name, func):
    def test(self):
        actual, expected = func()
        self.assertEqual(actual, expected)
    setattr(Preflight, "test_" + name, test)


for group, function in (("size", check_size), ("ppi", check_ppi)):
    for i, row in enumerate(CASES[group]):
        add_case(group + str(i), lambda row=row, function=function: function(row))

EXPECTED = {
    "order": [(1, "主背景", (6000, 3000)), (2, "左展板", (800, 2000)), (3, "右展板", (800, 1900))],
    "subset": [(1, "A", (250, 400)), (3, "C", (75, 150))],
    "metres": [(1, "橱窗", (1200, 600))],
    "unknown": [(1, "比例未定", None)],
    "escaped": [(1, "A\\B\t行\n二\r尾", (30, 20))],
    "empty": [(1, "", (40, 40))],
    "custom": [(1, "小样", (F("0.666667"), 2))],
    "geometry": [(1, "异常", None)]
}
for obj in REPORTS:
    add_case("report_" + obj["id"], lambda obj=obj: (parse(obj["tsv"]), EXPECTED[obj["id"]]))


def rejection(text):
    try:
        parse(text)
    except ValueError:
        return True, True
    return False, True


for i, (src, dst) in enumerate([
        ("AUDIT/1", "AUDIT/2"), ("count=3", "count=2"), ("unit=mm", "unit=px"),
        ("scale=1:10", "scale=?"), ("scale=1:10", "scale=1:0"), ("width", "height"),
        ("\n2\t", "\n1\t"), ("主背景", "主\t背景"), ("主背景", r"\q"),
        ("6000", "6001"), ("6000", "6000.0000001"), ("6000", "?"),
        ("\t600\t", "\t0\t"), ("\t300\t", "\t?\t"), ("1900", "NaN")]):
    add_case("reject" + str(i), lambda src=src, dst=dst: rejection(REPORTS[0]["tsv"].replace(src, dst, 1)))


if __name__ == "__main__":
    if sys.argv[1:] == ["--reports"]:
        transmitted = json.loads(sys.stdin.buffer.read())
        if transmitted != REPORTS or {r["id"]: parse(r["tsv"]) for r in transmitted} != EXPECTED:
            raise SystemExit("report mismatch")
        print(len(transmitted), "reports verified")
    else:
        unittest.main()
