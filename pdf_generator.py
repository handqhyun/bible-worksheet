"""성경 워크시트 PDF 생성 모듈"""

import os
import requests
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm, cm
from reportlab.lib.colors import HexColor, black, white
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY


FONT_DIR = os.path.join(os.path.dirname(__file__), "fonts")
FONT_REGULAR = os.path.join(FONT_DIR, "NanumGothic-Regular.ttf")
FONT_BOLD = os.path.join(FONT_DIR, "NanumGothic-Bold.ttf")
FONT_EXTRABOLD = os.path.join(FONT_DIR, "NanumGothic-ExtraBold.ttf")

NANUM_REGULAR_URL = "https://github.com/google/fonts/raw/main/ofl/nanumgothic/NanumGothic-Regular.ttf"
NANUM_BOLD_URL = "https://github.com/google/fonts/raw/main/ofl/nanumgothic/NanumGothic-Bold.ttf"
NANUM_EXTRABOLD_URL = "https://github.com/google/fonts/raw/main/ofl/nanumgothic/NanumGothic-ExtraBold.ttf"


def ensure_fonts():
    """나눔고딕 폰트가 없으면 다운로드"""
    os.makedirs(FONT_DIR, exist_ok=True)
    fonts = [
        (FONT_REGULAR, NANUM_REGULAR_URL),
        (FONT_BOLD, NANUM_BOLD_URL),
        (FONT_EXTRABOLD, NANUM_EXTRABOLD_URL),
    ]
    for path, url in fonts:
        if not os.path.exists(path):
            print(f"폰트 다운로드 중: {os.path.basename(path)}...")
            resp = requests.get(url, timeout=30)
            resp.raise_for_status()
            with open(path, "wb") as f:
                f.write(resp.content)
            print(f"  완료: {path}")


def register_fonts():
    """ReportLab에 폰트 등록"""
    ensure_fonts()
    pdfmetrics.registerFont(TTFont("NanumGothic", FONT_REGULAR))
    pdfmetrics.registerFont(TTFont("NanumGothicBold", FONT_BOLD))
    pdfmetrics.registerFont(TTFont("NanumGothicExtraBold", FONT_EXTRABOLD))


# 색상 정의
COLOR_PRIMARY = HexColor("#2C3E50")      # 진한 남색
COLOR_ACCENT = HexColor("#3498DB")       # 파란색
COLOR_LIGHT_BG = HexColor("#F0F4F8")     # 연한 배경
COLOR_BORDER = HexColor("#BDC3C7")       # 회색 테두리
COLOR_DARK_TEXT = HexColor("#2C3E50")     # 본문 텍스트
COLOR_SECTION_BG = HexColor("#EBF5FB")   # 섹션 배경
COLOR_WARM = HexColor("#E74C3C")         # 강조 (빨간)


def draw_rounded_rect(c, x, y, w, h, radius=3*mm, fill_color=None, stroke_color=None):
    """둥근 모서리 사각형"""
    c.saveState()
    if fill_color:
        c.setFillColor(fill_color)
    if stroke_color:
        c.setStrokeColor(stroke_color)
        c.setLineWidth(0.5)

    p = c.beginPath()
    p.moveTo(x + radius, y)
    p.lineTo(x + w - radius, y)
    p.arcTo(x + w - radius, y, x + w, y + radius, 0, 90)
    p.lineTo(x + w, y + h - radius)
    p.arcTo(x + w - radius, y + h - radius, x + w, y + h, 0, 90)
    p.lineTo(x + radius, y + h)
    p.arcTo(x, y + h - radius, x + radius, y + h, 0, 90)
    p.lineTo(x, y + radius)
    p.arcTo(x, y, x + radius, y + radius, 0, 90)
    p.close()

    if fill_color and stroke_color:
        c.drawPath(p, fill=1, stroke=1)
    elif fill_color:
        c.drawPath(p, fill=1, stroke=0)
    elif stroke_color:
        c.drawPath(p, fill=0, stroke=1)
    c.restoreState()


def draw_section_header(c, x, y, width, title, icon_text="", color=COLOR_ACCENT):
    """섹션 헤더 그리기"""
    header_height = 7 * mm
    draw_rounded_rect(c, x, y - header_height, width, header_height,
                      radius=2*mm, fill_color=color)
    c.setFillColor(white)
    c.setFont("NanumGothicBold", 10)
    label = f"{icon_text} {title}" if icon_text else title
    c.drawString(x + 4*mm, y - header_height + 2*mm, label)
    return y - header_height


def draw_lined_area(c, x, y, width, num_lines, line_spacing=8*mm):
    """줄이 있는 쓰기 영역"""
    for i in range(num_lines):
        line_y = y - (i + 1) * line_spacing
        c.setStrokeColor(HexColor("#D5DBDB"))
        c.setLineWidth(0.3)
        c.line(x, line_y, x + width, line_y)
    return y - num_lines * line_spacing


def wrap_text_lines(text, font_name, font_size, max_width):
    """텍스트를 주어진 너비에 맞게 줄바꿈"""
    words = text.split()
    lines = []
    current_line = ""

    for word in words:
        test_line = f"{current_line} {word}".strip() if current_line else word
        test_width = pdfmetrics.stringWidth(test_line, font_name, font_size)
        if test_width <= max_width:
            current_line = test_line
        else:
            if current_line:
                lines.append(current_line)
            current_line = word
    if current_line:
        lines.append(current_line)
    return lines


def generate_worksheet_pdf(data, output_path):
    """
    워크시트 PDF 생성

    data = {
        "chapter_title": "창세기 1장",
        "icebreaker_question": "...",
        "main_passage_ref": "창세기 1:1-5",
        "main_passage_text": "...",
        "application_question": "...",
        "memory_verse_ref": "창세기 1:1",
        "memory_verse_text": "...",
    }
    """
    register_fonts()

    page_w, page_h = landscape(A4)  # 297mm x 210mm
    c = canvas.Canvas(output_path, pagesize=landscape(A4))

    mid_x = page_w / 2
    margin = 10 * mm
    col_width = mid_x - 2 * margin

    # ── 접선 (가운데 점선) ──
    c.setStrokeColor(HexColor("#CCCCCC"))
    c.setLineWidth(0.5)
    c.setDash(3, 3)
    c.line(mid_x, 0, mid_x, page_h)
    c.setDash()

    # ================================================================
    # 오른쪽 반 (앞면/표지) - 접었을 때 앞에 보이는 면
    # ================================================================
    rx = mid_x + margin
    ry = page_h - margin

    # 상단 장식 바
    c.setFillColor(COLOR_PRIMARY)
    c.rect(mid_x, page_h - 4*mm, mid_x, 4*mm, fill=1, stroke=0)

    # 제목
    ry -= 15 * mm
    c.setFillColor(COLOR_PRIMARY)
    c.setFont("NanumGothicExtraBold", 22)
    title_text = data.get("chapter_title", "성경 워크시트")
    title_width = pdfmetrics.stringWidth(title_text, "NanumGothicExtraBold", 22)
    c.drawString(rx + (col_width - title_width) / 2, ry, title_text)

    # 부제
    ry -= 8 * mm
    c.setFont("NanumGothic", 10)
    c.setFillColor(COLOR_ACCENT)
    subtitle = "Bible Worksheet"
    sub_w = pdfmetrics.stringWidth(subtitle, "NanumGothic", 10)
    c.drawString(rx + (col_width - sub_w) / 2, ry, subtitle)

    # 구분선
    ry -= 5 * mm
    c.setStrokeColor(COLOR_ACCENT)
    c.setLineWidth(1)
    line_len = 40 * mm
    c.line(rx + (col_width - line_len) / 2, ry,
           rx + (col_width + line_len) / 2, ry)

    # 이름 / 조 입력란
    ry -= 15 * mm
    box_w = col_width / 2 - 3 * mm

    # 이름 박스
    draw_rounded_rect(c, rx, ry - 12*mm, box_w, 12*mm,
                      radius=2*mm, stroke_color=COLOR_BORDER)
    c.setFont("NanumGothicBold", 9)
    c.setFillColor(COLOR_DARK_TEXT)
    c.drawString(rx + 3*mm, ry - 4*mm, "이름")
    c.setStrokeColor(COLOR_BORDER)
    c.setLineWidth(0.3)
    c.line(rx + 3*mm, ry - 9*mm, rx + box_w - 3*mm, ry - 9*mm)

    # 조 박스
    box2_x = rx + box_w + 6 * mm
    draw_rounded_rect(c, box2_x, ry - 12*mm, box_w, 12*mm,
                      radius=2*mm, stroke_color=COLOR_BORDER)
    c.setFont("NanumGothicBold", 9)
    c.drawString(box2_x + 3*mm, ry - 4*mm, "소속 조")
    c.line(box2_x + 3*mm, ry - 9*mm, box2_x + box_w - 3*mm, ry - 9*mm)

    # 아이스브레이커 질문 섹션
    ry -= 25 * mm
    header_y = draw_section_header(c, rx, ry, col_width,
                                    "Ice Breaking", "Q.", COLOR_ACCENT)

    ry = header_y - 3 * mm
    draw_rounded_rect(c, rx, ry - 50*mm, col_width, 50*mm,
                      radius=2*mm, fill_color=COLOR_LIGHT_BG, stroke_color=COLOR_BORDER)

    # 질문 텍스트
    c.setFont("NanumGothic", 9)
    c.setFillColor(COLOR_DARK_TEXT)
    q_text = data.get("icebreaker_question", "")
    q_lines = wrap_text_lines(q_text, "NanumGothic", 9, col_width - 10*mm)
    text_y = ry - 6 * mm
    for line in q_lines:
        c.drawString(rx + 5*mm, text_y, line)
        text_y -= 5 * mm

    # 답변 줄
    answer_y = ry - 20 * mm
    for i in range(3):
        ly = answer_y - i * 9 * mm
        c.setStrokeColor(HexColor("#D5DBDB"))
        c.setLineWidth(0.3)
        c.line(rx + 3*mm, ly, rx + col_width - 3*mm, ly)

    # 기도제목 섹션 (오른쪽 하단)
    ry -= 60 * mm
    header_y = draw_section_header(c, rx, ry, col_width,
                                    "기도제목", ":", COLOR_WARM)

    ry = header_y - 3 * mm
    prayer_h = page_h - margin - (page_h - ry) - margin - 4*mm
    if prayer_h < 30*mm:
        prayer_h = 30*mm
    draw_rounded_rect(c, rx, ry - prayer_h, col_width, prayer_h,
                      radius=2*mm, stroke_color=COLOR_BORDER)

    num_prayer_lines = int(prayer_h / (8*mm)) - 1
    for i in range(num_prayer_lines):
        ly = ry - 8*mm - i * 8*mm
        c.setStrokeColor(HexColor("#D5DBDB"))
        c.setLineWidth(0.3)
        c.line(rx + 3*mm, ly, rx + col_width - 3*mm, ly)

    # ================================================================
    # 왼쪽 반 (뒷면/내용) - 접었을 때 안쪽에 보이는 면
    # ================================================================
    lx = margin
    ly_start = page_h - margin

    # 상단 장식 바
    c.setFillColor(COLOR_PRIMARY)
    c.rect(0, page_h - 4*mm, mid_x, 4*mm, fill=1, stroke=0)

    ly = ly_start - 8 * mm

    # ── 주요 본문 섹션 ──
    header_y = draw_section_header(c, lx, ly, col_width,
                                    "오늘의 말씀", ">>", COLOR_PRIMARY)

    ly = header_y - 3 * mm

    # 본문 참조
    c.setFont("NanumGothicBold", 9)
    c.setFillColor(COLOR_ACCENT)
    passage_ref = data.get("main_passage_ref", "")
    c.drawString(lx + 4*mm, ly - 5*mm, passage_ref)
    ly -= 10 * mm

    # 본문 텍스트
    passage_text = data.get("main_passage_text", "")
    passage_lines = wrap_text_lines(passage_text, "NanumGothic", 8.5, col_width - 10*mm)

    # 본문 박스 높이 계산
    passage_box_h = max(len(passage_lines) * 4.5*mm + 8*mm, 25*mm)
    draw_rounded_rect(c, lx, ly - passage_box_h, col_width, passage_box_h,
                      radius=2*mm, fill_color=HexColor("#FDFEFE"), stroke_color=COLOR_BORDER)

    c.setFont("NanumGothic", 8.5)
    c.setFillColor(COLOR_DARK_TEXT)
    text_y = ly - 5 * mm
    for line in passage_lines:
        c.drawString(lx + 5*mm, text_y, line)
        text_y -= 4.5 * mm

    ly -= passage_box_h + 5 * mm

    # ── 적용 질문 섹션 ──
    header_y = draw_section_header(c, lx, ly, col_width,
                                    "삶에 적용하기", "!", COLOR_ACCENT)

    ly = header_y - 3 * mm
    app_q = data.get("application_question", "")
    app_lines = wrap_text_lines(app_q, "NanumGothic", 9, col_width - 10*mm)

    app_box_h = 35 * mm
    draw_rounded_rect(c, lx, ly - app_box_h, col_width, app_box_h,
                      radius=2*mm, fill_color=COLOR_LIGHT_BG, stroke_color=COLOR_BORDER)

    c.setFont("NanumGothic", 9)
    c.setFillColor(COLOR_DARK_TEXT)
    text_y = ly - 5 * mm
    for line in app_lines:
        c.drawString(lx + 5*mm, text_y, line)
        text_y -= 5 * mm

    # 답변 줄
    answer_start = ly - 18 * mm
    for i in range(2):
        a_y = answer_start - i * 8 * mm
        c.setStrokeColor(HexColor("#D5DBDB"))
        c.setLineWidth(0.3)
        c.line(lx + 3*mm, a_y, lx + col_width - 3*mm, a_y)

    ly -= app_box_h + 5 * mm

    # ── 암송 구절 섹션 ──
    header_y = draw_section_header(c, lx, ly, col_width,
                                    "한 구절 암송", "*", HexColor("#27AE60"))

    ly = header_y - 3 * mm
    verse_ref = data.get("memory_verse_ref", "")
    verse_text = data.get("memory_verse_text", "")

    verse_lines = wrap_text_lines(verse_text, "NanumGothicBold", 10, col_width - 14*mm)
    verse_box_h = max(len(verse_lines) * 5.5*mm + 16*mm, 25*mm)

    draw_rounded_rect(c, lx, ly - verse_box_h, col_width, verse_box_h,
                      radius=2*mm, fill_color=HexColor("#EAFAF1"), stroke_color=HexColor("#27AE60"))

    # 따옴표 장식
    c.setFont("NanumGothicExtraBold", 24)
    c.setFillColor(HexColor("#27AE60"))
    c.drawString(lx + 4*mm, ly - 10*mm, "\u201C")

    # 암송 구절 텍스트
    c.setFont("NanumGothicBold", 10)
    c.setFillColor(COLOR_DARK_TEXT)
    text_y = ly - 10 * mm
    for line in verse_lines:
        c.drawString(lx + 12*mm, text_y, line)
        text_y -= 5.5 * mm

    # 구절 참조
    c.setFont("NanumGothic", 8)
    c.setFillColor(HexColor("#27AE60"))
    c.drawRightString(lx + col_width - 5*mm, ly - verse_box_h + 4*mm, f"- {verse_ref}")

    # ── 하단 푸터 ──
    c.setFont("NanumGothic", 7)
    c.setFillColor(HexColor("#95A5A6"))
    c.drawString(lx, margin - 2*mm, "Bible Worksheet")
    c.drawRightString(lx + col_width, margin - 2*mm, data.get("chapter_title", ""))

    c.save()
    return output_path
