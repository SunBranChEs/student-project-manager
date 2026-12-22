"""以老师提供的 Word 模板为底稿生成实验报告交付文件。"""

from copy import deepcopy
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_PATH = WORKSPACE_ROOT / "附件2：实验报告模板.docx"
OUTPUT_PATH = PROJECT_ROOT / "docs" / "实验报告_待补充个人信息.docx"
SCREENSHOTS = PROJECT_ROOT / "screenshots"


def replace_text_preserving_style(paragraph, old_text: str, new_text: str) -> None:
    """在已有段落的第一个文本运行中替换内容并保留其格式。"""
    full_text = "".join(run.text for run in paragraph.runs)
    if old_text not in full_text:
        raise ValueError(f"模板中没有找到文本：{old_text}")
    if not paragraph.runs:
        paragraph.add_run(full_text.replace(old_text, new_text, 1))
        return
    paragraph.runs[0].text = full_text.replace(old_text, new_text, 1)
    for run in paragraph.runs[1:]:
        run.text = ""


def set_cell_value(cell, value: str) -> None:
    """在模板单元格中填入占位信息，保留原有段落属性。"""
    paragraph = cell.paragraphs[0]
    if paragraph.runs:
        paragraph.runs[0].text = value
        for run in paragraph.runs[1:]:
            run.text = ""
    else:
        paragraph.add_run(value)


def insert_after(reference_paragraph, new_paragraph) -> None:
    """把新段落插到指定模板段落之后。"""
    reference_paragraph._p.addnext(new_paragraph._p)


def add_text_after(document: Document, reference_paragraph, text: str, bold: bool = False):
    """插入正文段落并应用模板正文风格。"""
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.first_line_indent = Cm(0.74)
    paragraph.paragraph_format.line_spacing = 1.5
    paragraph.paragraph_format.space_after = Pt(6)
    run = paragraph.add_run(text)
    run.bold = bold
    run.font.name = "宋体"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    run.font.size = Pt(10.5)
    insert_after(reference_paragraph, paragraph)
    return paragraph


def add_bullet_after(document: Document, reference_paragraph, text: str):
    """插入一个易读的编号式正文条目。"""
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.left_indent = Cm(0.74)
    paragraph.paragraph_format.first_line_indent = Cm(-0.55)
    paragraph.paragraph_format.line_spacing = 1.4
    paragraph.paragraph_format.space_after = Pt(4)
    run = paragraph.add_run(text)
    run.font.name = "宋体"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    run.font.size = Pt(10.5)
    insert_after(reference_paragraph, paragraph)
    return paragraph


def add_picture_after(document: Document, reference_paragraph, image_path: Path, caption: str):
    """以行内方式插入真实运行截图和题注。"""
    picture_paragraph = document.add_paragraph()
    picture_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    picture_paragraph.paragraph_format.keep_with_next = True
    picture_paragraph.add_run().add_picture(str(image_path), width=Cm(15.5))
    insert_after(reference_paragraph, picture_paragraph)

    caption_paragraph = document.add_paragraph()
    caption_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption_paragraph.paragraph_format.space_after = Pt(8)
    caption_run = caption_paragraph.add_run(caption)
    caption_run.font.name = "宋体"
    caption_run._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    caption_run.font.size = Pt(9)
    insert_after(picture_paragraph, caption_paragraph)
    return caption_paragraph


def add_page_break_after(document: Document, reference_paragraph):
    """在章节内容后增加分页，避免截图挤压下一节标题。"""
    paragraph = document.add_paragraph()
    paragraph.add_run().add_break()
    paragraph.runs[0]._r.get_or_add_br().set(qn("w:type"), "page") if False else None
    br = OxmlElement("w:br")
    br.set(qn("w:type"), "page")
    paragraph._p.clear_content()
    run = OxmlElement("w:r")
    run.append(br)
    paragraph._p.append(run)
    insert_after(reference_paragraph, paragraph)
    return paragraph


def fill_report() -> None:
    """复制模板结构，填入真实项目内容和待补充字段。"""
    document = Document(TEMPLATE_PATH)

    cover_values = {
        "课程名称：": "课程名称：Python 程序设计",
        "课程代码：": "课程代码：待用户补充",
        "学生姓名：": "学生姓名：待用户补充",
        "学    号：": "学    号：待用户补充",
        "开课学院：": "开课学院：待用户补充",
        "指导教师：": "指导教师：待用户补充",
        "实验成绩：": "实验成绩：待教师评定",
    }
    for paragraph in document.paragraphs:
        for label, value in cover_values.items():
            if label in paragraph.text:
                replace_text_preserving_style(paragraph, paragraph.text, value)

    table = document.tables[0]
    values = {
        (0, 1): "Python 程序设计",
        (0, 3): "待用户补充",
        (1, 1): "待用户补充",
        (1, 3): "待用户补充",
        (2, 1): "待用户补充",
        (2, 3): "待用户补充",
        (3, 1): "学生项目管理系统",
        (3, 3): "待用户补充",
        (4, 1): "2026年秋季学期，具体日期待用户补充",
        (4, 3): "待教师评定",
    }
    for (row, column), value in values.items():
        set_cell_value(table.cell(row, column), value)

    headings = {paragraph.text.strip(): paragraph for paragraph in document.paragraphs}

    anchor = headings["一、实验（上机）目的"]
    anchor = add_text_after(document, anchor, "本实验以学生项目管理系统为载体，综合运用 Python 基础语法、普通函数、模块组织、异常处理、SQLite 数据库和 Tkinter 图形界面，完成一个可运行、可验证的课程项目。")
    anchor = add_text_after(document, anchor, "实验重点是理解学生、项目、选题、任务和成绩之间的关系，掌握参数化 SQL、主键外键、输入校验、增删改查、条件筛选、聚合统计和数据持久化，并能够解释 AI 辅助生成代码的作用、修改依据和测试证据。")

    anchor = headings["二、实验（上机）内容"]
    items = [
        "1．使用 SQLite 建立学生、项目、选题关系、任务、成绩五张数据表。",
        "2．实现学生和项目的新增、修改、删除、列表与精确查询。",
        "3．实现学生选题和教师分配，并检查重复选题和项目名额。",
        "4．将五类数据接入统一的 Tkinter 中文界面；任务和成绩基础版按审核方案只读展示。",
        "5．实现项目参与人数、班级学生人数统计，以及按学号插入排序。",
        "6．使用临时数据库完成18项自动化测试，验证持久化、并发名额、关联删除和异常输入。",
    ]
    for item in items:
        anchor = add_bullet_after(document, anchor, item)

    anchor = headings["三、实验设备或上机环境"]
    environment_lines = [
        "硬件环境：Windows 个人计算机，具体型号待用户补充。",
        "操作系统：Windows 10/11，具体版本待用户补充。",
        "语言环境：Python 3.13.7（项目要求 Python 3.10+）。",
        "图形与数据库：Tk 8.6、SQLite 3.50.4，均通过 Python 标准库调用。",
        "第三方运行依赖：无。项目 requirements.txt 如实记录仅使用标准库。",
        "开发与 AI 辅助工具：ChatGPT（Codex 桌面应用）；具体模型及免费资格待用户补充确认。",
    ]
    for line in environment_lines:
        anchor = add_bullet_after(document, anchor, line)

    anchor = headings["四、实验（上机）步骤及结果"]
    steps = [
        "1．需求与设计：阅读任务书和老师截图，形成需求分析与总体设计，明确基本要求、提高要求和待确认规则。",
        "2．数据库与骨架：集中配置数据库路径，使用 CREATE TABLE IF NOT EXISTS 建立五表，每次连接启用外键。",
        "3．业务开发：分模块实现学生、项目、选题、只读目录查询、统计与输入校验，主要逻辑采用普通函数。",
        "4．界面整合：建立统一首页、侧边导航、顶部标题、统计卡片、表格、筛选区和中文弹窗。",
        "5．测试：使用独立临时数据库运行18项测试，结果为 Ran 18 tests in 2.716s，OK；项目编译退出码为0。",
        "6．数据保护：测试结束后正式数据库五表记录数均为0，foreign_keys=1，integrity_check=ok。",
    ]
    for step in steps:
        anchor = add_bullet_after(document, anchor, step)
    anchor = add_picture_after(document, anchor, SCREENSHOTS / "01_home.png", "图1  系统首页与实时统计卡片")
    anchor = add_picture_after(document, anchor, SCREENSHOTS / "02_students.png", "图2  学生管理页面")
    anchor = add_picture_after(document, anchor, SCREENSHOTS / "03_projects.png", "图3  项目管理页面")
    anchor = add_picture_after(document, anchor, SCREENSHOTS / "04_enrollments.png", "图4  选题管理页面")
    anchor = add_picture_after(document, anchor, SCREENSHOTS / "07_statistics.png", "图5  统计分析页面")

    anchor = headings["五、实验（上机）结果分析及思考题"]
    analysis_lines = [
        "系统已完成五表初始化、学生/项目管理、选题名额与防重、五类展示、两项统计和统一中文界面。任务与成绩页面依据审核方案保持只读，未把未确认功能冒充为完成。",
        "插入排序使用普通循环，平均和最坏复杂度为 O(n²)，适合课程小规模数据演示；若记录规模很大，应优先使用数据库 ORDER BY 或 Python 内置排序。",
        "项目名额使用事务内检查，并通过两个连接并发争抢最后一个名额的测试；最终只能成功一条，说明不会因顺序竞争导致超额。",
        "仍待确认的风险包括分数范围、负责人是否必须为项目成员、成绩是否必须对应选题关系、跨项目数量和关联删除政策。确认前采用安全拦截或只读展示。",
        "AI 辅助用于代码生成、环境与错误排查、测试编写和文档整理。本人对代码逐行理解、额外修改和免费模型信息仍需在提交前由用户本人补充并准备答辩。",
    ]
    for line in analysis_lines:
        anchor = add_text_after(document, anchor, line)

    score_heading = headings["六、实验（上机）项目成绩评定表（若该实验或上机项目只支撑一个教学目标，则不需要此部分，发给学生前删除说明文字）"]
    note = add_text_after(document, score_heading, "说明：教学目标、各项评分和总分均待教师或课程要求确认，本报告未填写或推测成绩。模板说明文字保留，是否删除待用户向老师确认。")
    note.runs[0].italic = True

    score_table = document.tables[1]
    for row_index in range(1, len(score_table.rows)):
        for column_index in range(1, len(score_table.columns)):
            set_cell_value(score_table.cell(row_index, column_index), "待教师评定")

    for section in document.sections:
        for paragraph in section.footer.paragraphs:
            if not paragraph.text.strip():
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = paragraph.add_run("学生项目管理系统实验报告")
                run.font.name = "宋体"
                run._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
                run.font.size = Pt(9)

    document.core_properties.title = "学生项目管理系统实验报告"
    document.core_properties.subject = "Python 程序设计课程项目"
    document.core_properties.author = "待用户补充"
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    document.save(OUTPUT_PATH)
    print(OUTPUT_PATH)


if __name__ == "__main__":
    fill_report()
