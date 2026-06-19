#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""정신건강 챗봇 비교 분석 PPT 생성 스크립트"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

# ---- 색상 팔레트 ----
NAVY   = RGBColor(0x1F, 0x33, 0x55)   # 제목/강조
BLUE   = RGBColor(0x2E, 0x6F, 0xB5)   # 헤더
LIGHT  = RGBColor(0xEA, 0xF1, 0xFA)   # 행 음영
GRAY   = RGBColor(0x55, 0x55, 0x55)
WHITE  = RGBColor(0xFF, 0xFF, 0xFF)
RED    = RGBColor(0xC0, 0x39, 0x2B)
GREEN  = RGBColor(0x1E, 0x8A, 0x4C)

# 한글 폰트 (macOS)
FONT = "Apple SD Gothic Neo"

prs = Presentation()
prs.slide_width  = Inches(13.333)   # 16:9
prs.slide_height = Inches(7.5)
SW, SH = prs.slide_width, prs.slide_height
BLANK = prs.slide_layouts[6]


def add_bg(slide):
    s = slide.shapes.add_shape(1, 0, 0, SW, SH)
    s.fill.solid(); s.fill.fore_color.rgb = WHITE
    s.line.fill.background()
    slide.shapes._spTree.remove(s._element)
    slide.shapes._spTree.insert(2, s._element)
    return s


def set_font(run, size, bold=False, color=NAVY):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = FONT


def add_text(slide, left, top, width, height, text, size, bold=False,
             color=NAVY, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame; tf.word_wrap = True
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]; p.alignment = align
    r = p.add_run(); r.text = text
    set_font(r, size, bold, color)
    return tb


def add_title_bar(slide, title, subtitle=None):
    bar = slide.shapes.add_shape(1, 0, 0, SW, Inches(1.15))
    bar.fill.solid(); bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()
    tf = bar.text_frame; tf.word_wrap = True
    tf.margin_left = Inches(0.45); tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    r = p.add_run(); r.text = title
    set_font(r, 26, True, WHITE)
    if subtitle:
        p2 = tf.add_paragraph()
        r2 = p2.add_run(); r2.text = subtitle
        set_font(r2, 13, False, RGBColor(0xCF, 0xDD, 0xEF))


def add_table(slide, rows, top, col_widths, header_color=BLUE, font_size=12,
              left=Inches(0.5)):
    n_rows = len(rows); n_cols = len(rows[0])
    total_w = sum(col_widths)
    height = Inches(0.5 * n_rows)
    tbl_shape = slide.shapes.add_table(n_rows, n_cols, left, top, total_w, height)
    tbl = tbl_shape.table
    # 컬럼 너비
    for i, w in enumerate(col_widths):
        tbl.columns[i].width = w
    for r_idx, row in enumerate(rows):
        for c_idx, cell_text in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.margin_left = Inches(0.08); cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.03); cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame; tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if c_idx > 0 else PP_ALIGN.LEFT
            r = p.add_run(); r.text = cell_text
            if r_idx == 0:
                set_font(r, font_size, True, WHITE)
                cell.fill.solid(); cell.fill.fore_color.rgb = header_color
            else:
                color = NAVY
                if "❌" in cell_text or "⚠️" in cell_text: color = RED
                elif "✅" in cell_text: color = GREEN
                set_font(r, font_size, c_idx == 0, color)
                cell.fill.solid()
                cell.fill.fore_color.rgb = LIGHT if r_idx % 2 == 0 else WHITE
    return tbl_shape


def add_footer(slide, page):
    add_text(slide, Inches(0.5), Inches(7.05), Inches(9), Inches(0.35),
             "정신건강 챗봇 비교 분석 · 2026-06-14", 9, False, GRAY)
    add_text(slide, Inches(12.0), Inches(7.05), Inches(1.0), Inches(0.35),
             str(page), 10, True, GRAY, PP_ALIGN.RIGHT)


# ============ 표지 ============
s = prs.slides.add_slide(BLANK); add_bg(s)
band = s.shapes.add_shape(1, 0, Inches(2.4), SW, Inches(2.7))
band.fill.solid(); band.fill.fore_color.rgb = NAVY; band.line.fill.background()
add_text(s, Inches(0.8), Inches(2.7), Inches(11.7), Inches(1.2),
         "정신건강 챗봇 비교 분석", 44, True, WHITE)
add_text(s, Inches(0.8), Inches(3.9), Inches(11.7), Inches(0.8),
         "글로벌 3종(Woebot · Wysa · Tess) vs 한국 트로스트(티티)", 22, False,
         RGBColor(0xCF, 0xDD, 0xEF))
add_text(s, Inches(0.8), Inches(5.4), Inches(11.7), Inches(0.6),
         "조사일: 2026-06-14  |  출처: dpsylab 외 공개 자료", 14, False, GRAY)

# ============ 슬라이드 1: 한눈에 ============
s = prs.slides.add_slide(BLANK); add_bg(s)
add_title_bar(s, "1. 한눈에 보는 4대 챗봇")
rows = [
    ["챗봇", "운영사 / 국가", "출시", "핵심 정체성", "현재 상태"],
    ["Woebot", "Woebot Health 🇺🇸", "2017", "CBT·DBT·IPT 자동화 챗봇", "⚠️ 소비자앱 종료(2025.6)→B2B"],
    ["Wysa", "Touchkin 🇮🇳", "2016", "챗봇+셀프케어 도구 하이브리드", "✅ 운영 중 (다국어 확장)"],
    ["Tess", "X2AI→Cass 🇺🇸", "2017", "자유 대화형 메시징 챗봇", "✅ 운영 중 (Cass 리브랜딩)"],
    ["트로스트(티티)", "휴마트→넛지 🇰🇷", "2015", "전문상담 연계형 한국 멘탈케어", "✅ 운영 중 (2025 인수·재편)"],
]
add_table(s, rows, Inches(1.5),
          [Inches(1.9), Inches(2.5), Inches(0.9), Inches(4.1), Inches(3.0)])
add_footer(s, 1)

# ============ 슬라이드 2: 대화방식 & 기술 ============
s = prs.slides.add_slide(BLANK); add_bg(s)
add_title_bar(s, "2. 대화 방식 & AI 기술")
rows = [
    ["구분", "대화 스타일", "AI 기술", "AI 비중"],
    ["Woebot", "버튼 선택식(닫힌 대화)", "규칙기반 + 제한적 NLP (안전성 우선)", "높음"],
    ["Wysa", "하이브리드", "사전작성 스크립트 + 적응형 NLP", "높음"],
    ["Tess", "자유 대화(가장 열림)", "감정 분석·학습형 대화 AI", "매우 높음"],
    ["트로스트", "감정스캐너·챗봇 보조", "딥러닝·NLP (ConvMFiT, NAACL 2019)", "보조적(사람 중심)"],
]
add_table(s, rows, Inches(1.5),
          [Inches(2.0), Inches(3.3), Inches(5.3), Inches(1.8)])
add_text(s, Inches(0.5), Inches(5.2), Inches(12.3), Inches(1.2),
         "💡 dpsylab 핵심 메시지: \"챗봇과의 친밀한 관계(우정) 자체가 치료 효과\" → Tess가 이 방향에 가장 근접",
         15, True, BLUE)
add_footer(s, 2)

# ============ 슬라이드 3: 치료기법 & 기능 ============
s = prs.slides.add_slide(BLANK); add_bg(s)
add_title_bar(s, "3. 치료 기법 & 주요 기능")
rows = [
    ["구분", "치료 기법", "주요 기능"],
    ["Woebot", "CBT + DBT + IPT (다중 모달리티)", "주제별 프로그램, 기분 추적, 심리교육"],
    ["Wysa", "CBT 중심", "명상·요가·호흡·CBT 워크북·수면, 유료 인간코치 연계"],
    ["Tess", "CBT + 긍정심리학", "SMS·WhatsApp·메신저 기반 대화 개입"],
    ["트로스트", "상담학 기반 + 자가검사", "감정스캐너·감정일기·마음정리보고서·심리검사·사운드테라피·전문 상담사 연계"],
]
add_table(s, rows, Inches(1.5),
          [Inches(2.0), Inches(4.0), Inches(6.4)])
add_footer(s, 3)

# ============ 슬라이드 4: 임상 근거 ============
s = prs.slides.add_slide(BLANK); add_bg(s)
add_title_bar(s, "4. 임상 근거 (가장 중요한 차별점)")
rows = [
    ["구분", "임상/학술 근거", "규제 인증"],
    ["Woebot", "RCT 다수 (2017 우울↓, 2023 청소년 비열등성)", "✅ FDA Breakthrough (WB001)"],
    ["Wysa", "peer-reviewed 연구 다수", "✅ FDA Breakthrough (불안·우울)"],
    ["Tess", "RCT (2018 JMIR, 대학생 우울·불안↓; 아르헨티나)", "—"],
    ["트로스트", "NLP 학술(NAACL 2019, KAIST), 정부 R&D·특허", "— (의학적 RCT·FDA 없음)"],
]
add_table(s, rows, Inches(1.45),
          [Inches(1.9), Inches(6.4), Inches(4.1)])
add_text(s, Inches(0.5), Inches(5.0), Inches(12.3), Inches(1.5),
         "⚠️ 핵심 구분:  글로벌 3종 = 임상 효능(RCT/FDA) 근거  /  트로스트 = NLP 기술 근거\n"
         "→ 기술 우수성 ≠ 치료 효과의 임상 증명",
         15, True, RED)
add_footer(s, 4)

# ============ 슬라이드 5: 접근성 & 언어 ============
s = prs.slides.add_slide(BLANK); add_bg(s)
add_title_bar(s, "5. 접근성 & 언어 지원")
rows = [
    ["구분", "채널", "지원 언어", "한국어"],
    ["Woebot", "전용 앱(종료됨)", "영어", "❌"],
    ["Wysa", "앱", "영·스페인·힌디·마라티·프랑스·독일·이탈리아·아랍·일본·브라질 (10종)", "❌"],
    ["Tess", "SMS·WhatsApp·메신저 (앱 불필요)", "다국어 표방", "△ (미확인)"],
    ["트로스트", "앱·웹 + 캐시워크 연동", "한국어 네이티브", "✅"],
]
add_table(s, rows, Inches(1.5),
          [Inches(1.8), Inches(3.2), Inches(6.5), Inches(0.9)], font_size=11)
add_text(s, Inches(0.5), Inches(5.2), Inches(12.3), Inches(1.0),
         "💡 글로벌 3종 모두 공식 한국어 미지원 → 국내 사용 시 트로스트 등 한국 서비스가 현실적 대안",
         15, True, BLUE)
add_footer(s, 5)

# ============ 슬라이드 6: 비즈니스 모델 ============
s = prs.slides.add_slide(BLANK); add_bg(s)
add_title_bar(s, "6. 비즈니스 모델 & 2025 동향")
rows = [
    ["구분", "수익 모델", "2025 동향"],
    ["Woebot", "B2C → B2B 엔터프라이즈", "FDA 규제 비용 부담으로 소비자앱 철수, 의료기관 전환"],
    ["Wysa", "프리미엄(무료+유료 코치)", "다국어 6종 추가, AI 안전성 이니셔티브"],
    ["Tess", "B2B 임팩트 솔루션", "Cass로 리브랜딩"],
    ["트로스트", "B2C 유료상담 + B2B EAP", "넛지헬스케어(캐시워크) 인수, '넛지 EAP' 출범·연동"],
]
add_table(s, rows, Inches(1.5),
          [Inches(2.0), Inches(3.8), Inches(6.6)])
add_footer(s, 6)

# ============ 슬라이드 7: 종합 인사이트 ============
s = prs.slides.add_slide(BLANK); add_bg(s)
add_title_bar(s, "7. 종합 인사이트 & 선택 가이드")
insights = [
    ("① 두 갈래의 진화 방향",
     "글로벌(Woebot/Wysa/Tess) → \"AI 단독 치료제\" 지향 (임상·규제 근거 집중)\n"
     "트로스트 → \"플랫폼·유통·B2B 통합형\" 한국 모델 (전문가 상담 + 대중 접근성)"),
    ("② 규제의 무게",
     "가장 과학적이라던 Woebot조차 FDA 인허가 비용으로 소비자앱 종료\n"
     "→ 임상 근거와 시장 지속가능성의 긴장"),
    ("③ 한국 시장 시사점",
     "글로벌 챗봇은 언어·임상 한국화 장벽 높음 / 트로스트는 한국어·전문가·캐시워크로 차별화\n"
     "→ 향후 비대면 진료 연계(검사→상담→진료) 확장 가능성"),
    ("④ 챗봇 선택 가이드",
     "임상 근거 최우선 → Wysa  |  자연스러운 대화 → Tess  |  한국어·전문가 상담 → 트로스트"),
]
y = 1.45
for head, body in insights:
    add_text(s, Inches(0.6), Inches(y), Inches(12.1), Inches(0.4), head, 16, True, BLUE)
    add_text(s, Inches(0.85), Inches(y + 0.42), Inches(11.8), Inches(0.85), body, 13, False, NAVY)
    y += 1.32
add_footer(s, 7)

out = "/Users/mackbook/Documents/project/counsellor/정신건강챗봇_비교분석.pptx"
prs.save(out)
print("saved:", out, "| slides:", len(prs.slides._sldIdLst))

