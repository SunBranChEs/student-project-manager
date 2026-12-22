"""把项目根目录的 AI_LOG.md 转换为排版规范的 Word 文档。"""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = PROJECT_ROOT / "AI_LOG.md"
OUTPUT_PATH = PROJECT_ROOT / "AI_LOG.docx"

BODY_FONT = "宋体"
HEADING_FONT = "微软雅黑"
CODE_FONT = "Consolas"


def set_run_font(run, font_name: str, size: float, *, bold: bool | None = None) -> None:
    """同时设置西文字体和中文字体，避免Word主题字体覆盖。"""
    run.font.name = font_name
    run.font.size = Pt(size)
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), font_name)
    if bold is not None:
        run.bold = bold


def set_cell_or_paragraph_shading(paragraph, fill: str) -> None:
    """为段落增加浅色背景。"""
    properties = paragraph._p.get_or_add_pPr()
    shading = properties.find(qn("w:shd"))
    if shading is None:
        shading = OxmlElement("w:shd")
        properties.append(shading)
    shading.set(qn("w:fill"), fill)


def add_left_border(paragraph, color: str = "4F81BD", size: str = "12") -> None:
    """为引用段落增加左侧竖线。"""
    properties = paragraph._p.get_or_add_pPr()
    borders = properties.find(qn("w:pBdr"))
    if borders is None:
        borders = OxmlElement("w:pBdr")
        properties.append(borders)
    left = OxmlElement("w:left")
    left.set(qn("w:val"), "single")
    left.set(qn("w:sz"), size)
    left.set(qn("w:space"), "8")
    left.set(qn("w:color"), color)
    borders.append(left)


def add_inline_content(paragraph, text: str, *, default_font: str = BODY_FONT) -> None:
    """识别Markdown中的粗体和行内代码，并保留普通文字。"""
    pattern = re.compile(r"(\*\*.*?\*\*|`[^`]+`)")
    position = 0
    for match in pattern.finditer(text):
        if match.start() > position:
            set_run_font(paragraph.add_run(text[position : match.start()]), default_font, 11)
        token = match.group(0)
        if token.startswith("**"):
            set_run_font(paragraph.add_run(token[2:-2]), BODY_FONT, 11, bold=True)
        else:
            run = paragraph.add_run(token[1:-1])
            set_run_font(run, CODE_FONT, 9.5)
            run.font.color.rgb = RGBColor(146, 64, 14)
        position = match.end()
    if position < len(text):
        set_run_font(paragraph.add_run(text[position:]), default_font, 11)


def set_keep_with_next(paragraph) -> None:
    """避免标题留在页尾而正文跑到下一页。"""
    paragraph.paragraph_format.keep_with_next = True


def configure_document(document: Document) -> None:
    """配置A4页面、中文字体、标题层级和页脚。"""
    section = document.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.35)
    section.bottom_margin = Cm(2.15)
    section.left_margin = Cm(2.55)
    section.right_margin = Cm(2.35)

    normal = document.styles["Normal"]
    normal.font.name = BODY_FONT
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
    normal.font.size = Pt(11)
    normal.paragraph_format.line_spacing = 1.35
    normal.paragraph_format.space_after = Pt(5)

    title = document.styles["Title"]
    title.font.name = HEADING_FONT
    title._element.rPr.rFonts.set(qn("w:eastAsia"), HEADING_FONT)
    title.font.size = Pt(22)
    title.font.bold = True
    title.font.color.rgb = RGBColor(31, 56, 100)
    title.paragraph_format.space_before = Pt(16)
    title.paragraph_format.space_after = Pt(18)
    for border in title.element.xpath("./w:pPr/w:pBdr/w:bottom"):
        border.set(qn("w:val"), "nil")

    heading_sizes = {"Heading 1": 16, "Heading 2": 13.5, "Heading 3": 12}
    heading_colors = {
        "Heading 1": RGBColor(31, 78, 121),
        "Heading 2": RGBColor(47, 84, 150),
        "Heading 3": RGBColor(68, 68, 68),
    }
    for style_name, size in heading_sizes.items():
        style = document.styles[style_name]
        style.font.name = HEADING_FONT
        style._element.rPr.rFonts.set(qn("w:eastAsia"), HEADING_FONT)
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = heading_colors[style_name]
        style.paragraph_format.space_before = Pt(12 if style_name == "Heading 1" else 8)
        style.paragraph_format.space_after = Pt(5)
        style.paragraph_format.keep_with_next = True

    for style_name in ("List Bullet", "List Number"):
        style = document.styles[style_name]
        style.font.name = BODY_FONT
        style._element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
        style.font.size = Pt(11)
        style.paragraph_format.left_indent = Cm(0.7)
        style.paragraph_format.first_line_indent = Cm(-0.35)
        style.paragraph_format.space_after = Pt(3)

    quote_style = document.styles.add_style("Prompt Quote", WD_STYLE_TYPE.PARAGRAPH)
    quote_style.font.name = BODY_FONT
    quote_style._element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
    quote_style.font.size = Pt(10.5)
    quote_style.font.color.rgb = RGBColor(64, 64, 64)
    quote_style.paragraph_format.left_indent = Cm(0.75)
    quote_style.paragraph_format.right_indent = Cm(0.35)
    quote_style.paragraph_format.space_before = Pt(2)
    quote_style.paragraph_format.space_after = Pt(3)
    quote_style.paragraph_format.line_spacing = 1.25

    code_style = document.styles.add_style("Code Block", WD_STYLE_TYPE.PARAGRAPH)
    code_style.font.name = CODE_FONT
    code_style._element.rPr.rFonts.set(qn("w:eastAsia"), "等线")
    code_style.font.size = Pt(9.5)
    code_style.font.color.rgb = RGBColor(45, 45, 45)
    code_style.paragraph_format.left_indent = Cm(0.65)
    code_style.paragraph_format.right_indent = Cm(0.4)
    code_style.paragraph_format.space_before = Pt(3)
    code_style.paragraph_format.space_after = Pt(3)
    code_style.paragraph_format.line_spacing = 1.05

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.LEFT
    footer_run = footer.add_run("学生项目管理系统  AI使用记录")
    set_run_font(footer_run, BODY_FONT, 9)
    footer_run.font.color.rgb = RGBColor(110, 110, 110)
    tab = OxmlElement("w:ptab")
    for attribute, value in (
        ("alignment", "right"),
        ("relativeTo", "margin"),
        ("leader", "none"),
    ):
        tab.set(qn("w:" + attribute), value)
    footer.add_run()._r.append(tab)
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer._p.append(field)

    document.core_properties.title = "人工智能工具使用记录"
    document.core_properties.subject = "学生项目管理系统课程项目AI使用过程"
    document.core_properties.author = ""
    document.core_properties.last_modified_by = ""


def add_body_paragraph(document: Document, text: str) -> None:
    """添加正文段落，并使自然段首行缩进。"""
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.first_line_indent = Cm(0.74)
    add_inline_content(paragraph, text)


def convert_markdown(source: str, output_path: Path) -> None:
    """将当前AI日志使用的Markdown结构转换为原生Word结构。"""
    document = Document()
    configure_document(document)

    lines = source.splitlines()
    in_code = False
    code_lines: list[str] = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```"):
            if in_code:
                paragraph = document.add_paragraph(style="Code Block")
                set_cell_or_paragraph_shading(paragraph, "F2F2F2")
                run = paragraph.add_run("\n".join(code_lines))
                set_run_font(run, CODE_FONT, 9.5)
                code_lines.clear()
                in_code = False
            else:
                in_code = True
            continue
        if in_code:
            code_lines.append(line)
            continue
        if not stripped or stripped == "---":
            continue
        if line.startswith("# "):
            paragraph = document.add_paragraph(style="Title")
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_inline_content(paragraph, line[2:].strip(), default_font=HEADING_FONT)
            subtitle = document.add_paragraph()
            subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
            subtitle_run = subtitle.add_run("学生项目管理系统课程项目")
            set_run_font(subtitle_run, HEADING_FONT, 11)
            subtitle_run.font.color.rgb = RGBColor(100, 100, 100)
            subtitle.paragraph_format.space_after = Pt(16)
            continue
        if line.startswith("## "):
            paragraph = document.add_paragraph(style="Heading 1")
            add_inline_content(paragraph, line[3:].strip(), default_font=HEADING_FONT)
            set_keep_with_next(paragraph)
            continue
        if line.startswith("### "):
            paragraph = document.add_paragraph(style="Heading 2")
            add_inline_content(paragraph, line[4:].strip(), default_font=HEADING_FONT)
            set_keep_with_next(paragraph)
            continue
        if line.startswith(">"):
            quote_text = line[1:].strip()
            if not quote_text:
                continue
            paragraph = document.add_paragraph(style="Prompt Quote")
            set_cell_or_paragraph_shading(paragraph, "F3F6FA")
            add_left_border(paragraph)
            add_inline_content(paragraph, quote_text)
            continue
        if re.match(r"^\d+\.\s+", stripped):
            item = re.sub(r"^\d+\.\s+", "", stripped)
            paragraph = document.add_paragraph(style="List Number")
            add_inline_content(paragraph, item)
            continue
        if stripped.startswith("- "):
            item = stripped[2:]
            if item.startswith("[ ] "):
                item = "☐ " + item[4:]
            elif item.startswith("[x] ") or item.startswith("[X] "):
                item = "☑ " + item[4:]
            paragraph = document.add_paragraph(style="List Bullet")
            add_inline_content(paragraph, item)
            continue
        if stripped.startswith("**") and stripped.endswith("**"):
            paragraph = document.add_paragraph()
            paragraph.paragraph_format.space_before = Pt(5)
            paragraph.paragraph_format.space_after = Pt(3)
            add_inline_content(paragraph, stripped)
            set_keep_with_next(paragraph)
            continue
        add_body_paragraph(document, stripped)

    if code_lines:
        paragraph = document.add_paragraph(style="Code Block")
        set_cell_or_paragraph_shading(paragraph, "F2F2F2")
        run = paragraph.add_run("\n".join(code_lines))
        set_run_font(run, CODE_FONT, 9.5)

    document.save(output_path)


def main() -> None:
    """读取AI日志并生成Word文档。"""
    source = SOURCE_PATH.read_text(encoding="utf-8")
    convert_markdown(source, OUTPUT_PATH)
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()
