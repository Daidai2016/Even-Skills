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


TABLE_HEADER = ("编号", "名称", "设计宽×高 (mm)", "比例", "成品宽×高 (mm)",
                "订单宽×高 (mm)", "Δ宽 (mm)", "Δ高 (mm)", "尺寸判定")
MM_COLUMNS = (2, 4, 5, 6, 7)
VERDICTS = ("符合 PASS", "不符合 FAIL", "风险提示 WARN", "待确认 UNKNOWN")


def check_table(text):
    """Check one copied output table without relying on a surrounding unit note."""
    lines = text.strip("\r\n").splitlines()
    if len(lines) < 2:
        raise ValueError("需要表头和至少一行数据")
    tsv = "\t" in lines[0]

    def cells(line):
        if tsv:
            return [part.strip() for part in line.split("\t")]
        parts = re.split(r"(?<!\\)\|", line.strip().removeprefix("|").removesuffix("|"))
        # Only whole-cell Markdown emphasis is presentation, never repair a broken unit or number.
        return [re.sub(r"^\*\*(.+)\*\*$", r"\1", part.strip()) for part in parts]

    header, *data = map(cells, lines)
    if len(header) != len(TABLE_HEADER):
        raise ValueError("请只提供九列差异表，保留表头")
    missing = [str(i + 1) for i in MM_COLUMNS if not header[i].endswith("(mm)")]
    if missing:
        raise ValueError("表头缺少 (mm) 的列号 " + "、".join(missing))
    if tuple(header) != TABLE_HEADER:
        raise ValueError("列名或顺序与九列表头不一致")
    if not tsv and all(re.fullmatch(r":?-{3,}:?", cell) for cell in data[0]):
        if len(data.pop(0)) != len(header):
            raise ValueError("分隔行列数错误")
    if not data:
        raise ValueError("缺少数据行")
    for number, row in enumerate(data, 1):
        if len(row) != len(header) or not re.fullmatch(r"[1-9][0-9]*", row[0]):
            raise ValueError(f"数据行 {number} 编号或列数错误")
        if not row[3] or any(not row[i] for i in MM_COLUMNS):
            raise ValueError(f"数据行 {number} 缺值应填 UNKNOWN")
        pairs = []
        for value in (row[2], row[4], row[5]):
            axes = ["UNKNOWN"] * 2 if value == "UNKNOWN" else [v.strip() for v in value.split("×")]
            if len(axes) != 2 or not all(re.fullmatch(r"[0-9]+(?:\.[0-9]+)?|UNKNOWN", v) for v in axes):
                raise ValueError(f"数据行 {number} 尺寸应为宽 × 高或 UNKNOWN")
            pairs.append(axes)
        for actual, order, delta in zip(pairs[1], pairs[2], row[6:8], strict=True):
            if "UNKNOWN" in (actual, order) and delta != "UNKNOWN":
                raise ValueError(f"数据行 {number} 缺少成品或订单读数，对应差值应填 UNKNOWN")
            if delta == "UNKNOWN" or re.fullmatch(r"0(?:\.0+)?", delta):
                continue
            if not re.fullmatch(r"[+−-][0-9]+(?:\.[0-9]+)?", delta) or not re.search("[1-9]", delta):
                raise ValueError(f"数据行 {number} 差值缺少正负号或格式有误")
        if "UNKNOWN" in row[6:8] and row[8] == "符合 PASS":
            raise ValueError(f"数据行 {number} 差值待核，不能判定尺寸符合")
        if row[8] not in VERDICTS:
            raise ValueError(f"数据行 {number} 需要中文判定和对应英文状态码")
    return data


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
        self.assertIn("v0.1.3", entry)
        for label in ("成品尺寸", "制作比例", "尺寸容差", "出血要求", "颜色模式", "目标 ICC",
                      "ICC 嵌入要求", "文件实际嵌入状态", "最低有效 PPI", "字体处理要求", "链接及嵌入要求", "输出格式及供应商要求"):
            self.assertIn(label, entry)
            self.assertIn("| " + label + " |", template)
        for label in ("颜色模式", "目标 ICC", "ICC 嵌入要求", "文件实际嵌入状态"):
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


class DeliveryExamples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.guide = (HERE.parents[1] / "skills/large-format-preflight.md").read_text("utf8")
        cls.template = (SKILL / "references/report-template.md").read_text("utf8")
        cls.inputs = re.findall(r"```text\n(.*?)\n```", cls.guide, re.S)

    def test_standalone_prompt(self):
        self.assertEqual(len(self.inputs), 2)
        for prompt in self.inputs:
            self.assertEqual(prompt.splitlines()[0], "$large-format-preflight")
        context, report = self.inputs[1].split("\nARTBOARD-AUDIT/1\n")
        self.assertIn("订单净尺寸以 mm", context)
        self.assertIn("制作单确认", context)
        self.assertIn("1:10", context)
        self.assertIn("单独粘贴报告时应追问订单和容差", self.guide)
        self.assertEqual("ARTBOARD-AUDIT/1\n" + report, REPORTS[0]["tsv"])

    def test_printed_rows_match_order_and_report(self):
        order = self.inputs[1].split("\nARTBOARD-AUDIT/1")[0]
        targets = re.findall(r"^(\d+) (\S+) (\d+) × (\d+)$", order, re.M)
        limit = positive(re.search(r"±(\d+) mm", order)[1])
        self.assertEqual(limit, 2)
        block = self.template.split("## 2.")[1].split("## 3.")[0]
        header, _, *rows = [line.strip("| ").split(" | ") for line in block.splitlines()
                            if line.startswith("|")]
        self.assertEqual([header[i] for i in (2, 4, 5, 6, 7)],
                         [f"{key} (mm)" for key in ("设计宽×高", "成品宽×高", "订单宽×高", "Δ宽", "Δ高")])
        sample = REPORTS[0]["tsv"]
        self.assertEqual(len(rows), 3)
        for data, board, goal, line in zip(rows, parse(sample), targets, sample.splitlines()[5:], strict=True):
            number, name, final = board
            self.assertEqual((str(number), name), goal[:2])
            width, height = map(positive, goal[2:])
            dx, dy = final[0] - width, final[1] - height
            verdict = "不符合 FAIL" if max(abs(dx), abs(dy)) > limit else "符合 PASS"
            design = " × ".join(line.split("\t")[2:4])
            self.assertEqual(data, [str(number), name, design, "1:10", f"{final[0]} × {final[1]}",
                                    f"{width} × {height}", str(dx).replace("-", "−"),
                                    str(dy).replace("-", "−"), verdict])

    def test_uncertainty_in_summary_and_close(self):
        intro, body = self.template.split("## 2.")
        for section in (intro, body.split("## 5.")[1]):
            self.assertIn("仅供预检，未经签样或投产批准", section)
            self.assertIn("冲突", section)
        for phrase in ("按画板对应净尺寸核算，出血口径待确认", "容差未提供，是否超差待确认",
                       "按报告核算", "原始画板高度待核实", "正式对单待确认", "假设试算"):
            self.assertIn(phrase, intro)
        rule = (SKILL / "references/size-and-scale.md").read_text("utf8")
        for source in (rule, body, self.guide):
            self.assertIn("重新检查，查看并手动复制报告，按原编号复核", source)
            self.assertNotIn("重新导出", source)
        self.assertIn("按来源分行", rule)
        for h, ratio, tolerance, expected in [(190, "1:10", None, "UNKNOWN"), (190, "?", 2, "UNKNOWN"),
                                              (190, "1:10", 2, "FAIL"), (200, "1:10", 2, "PASS")]:
            actual, _ = check_size(["来源核对", 80, h, "mm", ratio, 800, 2000, tolerance, expected])
            self.assertEqual(actual, expected)

    def test_groups_and_evidence(self):
        for text in (self.template, (SKILL / "references/production-checklist.md").read_text("utf8")):
            common, special = text.split("通用必查")[1].split("按工艺确认")
            for item in ("颜色模式", "目标 ICC", "ICC 嵌入要求", "文件实际嵌入状态"):
                self.assertEqual(common.count(f"| {item} |"), 1)
            for item in ("待确认", "拼接", "刀模", "白墨"):
                self.assertIn(item, special)

    def test_trial_boundaries(self):
        for phrase in ("手动点名", "同名技能", "勿覆盖", "只移出本次", "宿主可能", "未点名",
                       "全新机器", "v0.1.1-r1", "Windows 11", "v0.1.2-r1", "v0.1.3", "正式授权待核", "禁止转发"):
            self.assertIn(phrase, self.guide)


class UnitDisplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entry = (SKILL / "SKILL.md").read_text("utf8")
        template = (SKILL / "references/report-template.md").read_text("utf8")
        section = template.split("## 2.")[1].split("## 3.")[0]
        cls.table = "\n".join(line for line in section.splitlines() if line.startswith("|"))
        cls.header, cls.rule, *cls.rows = cls.table.splitlines()

    def test_unit_01_fixed_header_and_order(self):
        guide = (HERE.parents[1] / "skills/large-format-preflight.md").read_text("utf8")
        self.assertIn(self.table, guide)
        self.assertIn(self.header, self.entry.split("## 从订单开始")[0])
        self.assertIn("发出前单独检查差异表", self.entry)
        self.assertEqual(self.header.count("(mm)"), 5)
        rows = check_table(self.table)
        self.assertEqual([row[0] for row in rows], ["1", "2", "3"])
        self.assertEqual(rows[-1][6:], ["0", "−100", "不符合 FAIL"])

    def test_unit_02_clip_table_and_reject_missing_units(self):
        clipped = "\n".join([self.header, *self.rows])
        self.assertEqual(check_table(clipped), check_table(self.table))
        for i in MM_COLUMNS:
            field = TABLE_HEADER[i]
            for suffix in ("", " (cm)", " (PPI)"):
                bad = clipped.replace(field, field.removesuffix(" (mm)") + suffix)
                with self.subTest(column=i, suffix=suffix), self.assertRaisesRegex(ValueError, f"列号 {i+1}$"):
                    check_table(bad)
        with self.assertRaisesRegex(ValueError, "3、5、6、7、8"):
            check_table(clipped.replace(" (mm)", "").replace("右展板", "右展板 (mm)"))

    def test_unit_03_plain_text(self):
        text = "\t".join(TABLE_HEADER) + "\r\n" + self.rows[1].strip("| ").replace(" | ", "\t")
        self.assertEqual(check_table(text), [check_table(self.table)[1]])
        with self.assertRaises(ValueError):
            check_table(text.replace("Δ高 (mm)", "Δ高"))

    def test_emphasis_cannot_repair_broken_units_or_numbers(self):
        header = self.header.replace("Δ高 (mm)", "**Δ高 (mm)**")
        self.assertEqual(check_table(self.table.replace(self.header, header)), check_table(self.table))
        for value, broken in (("(mm)", "(m**m)"), ("−100", "−1**00"), ("FAIL", "FA**IL")):
            with self.subTest(broken=broken), self.assertRaises(ValueError):
                check_table(self.table.replace(value, broken, 1))

    def test_plain_text_preserves_asterisks(self):
        row = self.rows[-1].strip("| ").replace(" | ", "\t").replace("右展板", "A**B")
        text = "\t".join(TABLE_HEADER) + "\n" + row
        self.assertEqual(check_table(text)[0][1], "A**B")
        for unit in ("(m**m)", "**(mm)**"):
            with self.subTest(unit=unit), self.assertRaisesRegex(ValueError, "列号 3$"):
                check_table(text.replace("(mm)", unit, 1))

    def test_unit_04_monochrome(self):
        bold = self.table.replace("−100", "**−100**").replace("不符合 FAIL", "**不符合 FAIL**")
        self.assertEqual(check_table(bold), check_table(self.table))
        for wrong in ("❌", "FAIL", "不符合", "不符合 PASS"):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                check_table(self.table.replace("不符合 FAIL", wrong))

    def test_unit_05_mixed_units(self):
        design = [positive(v) * UNITS[u] for v, u in [(8, "cm"), ("0.2", "m")]]
        row = check_table(self.table)[1]
        self.assertEqual(row[2], " × ".join(map(str, design)))
        self.assertEqual(row[4], " × ".join(str(v * factor(row[3])) for v in design))
        with self.assertRaises(ValueError):
            check_table(self.table.replace("80 × 200", "8 cm × 0.2 m"))

    def test_unit_06_design_only(self):
        row = "| 6 | 展板 | 80 × 190 | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | 待确认 UNKNOWN |"
        self.assertEqual(check_table(self.header + "\n" + row)[0][3:8], ["UNKNOWN"] * 5)
        with self.assertRaises(ValueError):
            check_table(self.header + "\n" + row.replace("UNKNOWN", "", 2))

    def test_unit_07_missing_scale(self):
        row = "| 7 | 展板 | 80 × 190 | UNKNOWN | UNKNOWN | 800 × 2000 | UNKNOWN | UNKNOWN | 待确认 UNKNOWN |"
        with self.assertRaisesRegex(ValueError, "差值应填 UNKNOWN"):
            check_table(self.header + "\n" + row.replace(" | UNKNOWN | 待确认", " | 0 | 待确认"))
        self.assertEqual(check_table(self.header + "\n" + row)[0][6:8], ["UNKNOWN", "UNKNOWN"])

    def test_unit_08_missing_order(self):
        row = "| 8 | 展板 | 80 × 190 | 1:10 | 800 × 1900 | UNKNOWN | UNKNOWN | UNKNOWN | 待确认 UNKNOWN |"
        self.assertEqual(check_table(self.header + "\n" + row)[0][5:8], ["UNKNOWN"] * 3)
        with self.assertRaises(ValueError):
            check_table(self.header + "\n" + row.replace("待确认 UNKNOWN", "符合 PASS"))

    def test_one_axis_unknown(self):
        row = "| 8 | 展板 | UNKNOWN | UNKNOWN | 802 × 1900 | 800 × UNKNOWN | +2 | UNKNOWN | 待确认 UNKNOWN |"
        self.assertEqual(check_table(self.header + "\n" + row)[0][6:8], ["+2", "UNKNOWN"])
        with self.assertRaisesRegex(ValueError, "对应差值应填 UNKNOWN"):
            check_table(self.header + "\n" + row.replace("+2 | UNKNOWN", "+2 | 0"))

    def test_unit_09_missing_tolerance(self):
        row = self.rows[2].replace("不符合 FAIL", "待确认 UNKNOWN")
        status, _ = check_size(["无容差", 80, 190, "mm", "1:10", 800, 2000, None, "UNKNOWN"])
        self.assertEqual(check_table(self.header + "\n" + row)[0][6:], ["0", "−100", "待确认 " + status])

    def test_unit_10_signed_differences(self):
        row = "| 5 | 展板 | 802 × 1997 | 1:1 | 802 × 1997 | 800 × 2000 | +2 | −3 | 不符合 FAIL |"
        text = "\n".join([self.header, row, self.rows[1].replace("| 2 |", "| 6 |")])
        self.assertEqual([x[6:8] for x in check_table(text)], [["+2", "−3"], ["0", "0"]])
        for sign in ("+", "−"):
            with self.assertRaises(ValueError):
                check_table(text.replace(sign, ""))

    def test_unit_11_single_and_multiple(self):
        single = self.header + "\n" + self.rows[1]
        both = single + "\n" + self.rows[2].replace("| 3 |", "| 4 |")
        self.assertEqual([x[0] for x in check_table(single)], ["2"])
        self.assertEqual([x[0] for x in check_table(both)], ["2", "4"])
        with self.assertRaises(ValueError):
            check_table("\n".join(self.rows))

    def test_unit_12_six_column_input(self):
        report = CASES["unitDisplay"][-1][1].split("\n", 1)[1]
        self.assertEqual(report, REPORTS[1]["tsv"])
        actual = parse(report)
        self.assertEqual(actual, [(1, "A", (250, 400)), (3, "C", (75, 150))])
        self.assertEqual(actual[1][2][1] - 152, -2)
        row = "| 3 | C | 15 × 30 | 1:5 | 75 × 150 | 75 × 152 | 0 | −2 | 符合 PASS |"
        printed = check_table(self.header + "\n" + row)[0]
        self.assertEqual(printed[4], " × ".join(map(str, actual[1][2])))
        self.assertEqual(check_size(["C", 15, 30, "mm", "1:5", 75, 152, 2, "PASS"])[0],
                         printed[8].split()[-1])
        with self.assertRaises(ValueError):
            check_table(report)

    def test_unit_exercises(self):
        items = CASES["unitDisplay"]
        self.assertEqual([k for k, _, _ in items], [f"UNIT-{i:02}" for i in range(1, 13)])
        self.assertEqual(len({q for _, q, _ in items}), 12)
        self.assertTrue(all(q.strip() and rubric.strip() for _, q, rubric in items))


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
    if sys.argv[1:] == ["--table"]:
        try:
            data = check_table(sys.stdin.buffer.read().decode("utf-8-sig"))
        except ValueError as error:
            raise SystemExit(str(error)) from error
        print(f"九列差异表格式通过，共 {len(data)} 行。数值和依据仍需复核。")
    elif sys.argv[1:] == ["--reports"]:
        transmitted = json.loads(sys.stdin.buffer.read())
        if transmitted != REPORTS or {r["id"]: parse(r["tsv"]) for r in transmitted} != EXPECTED:
            raise SystemExit("report mismatch")
        print(len(transmitted), "reports verified")
    else:
        unittest.main()
