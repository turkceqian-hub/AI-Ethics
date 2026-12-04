"""Build minimalist, editorial-style PowerPoint deck + standalone speaker script (zero AI clichés).

Outputs:
    - reports/AI台灣植物辨識_期末簡報.pptx  (with embedded Speaker Notes on every slide)
    - reports/presentation_script.md       (printable two-speaker cue sheet)
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = PROJECT_ROOT / "reports"
PPTX_OUT = REPORTS_DIR / "AI台灣植物辨識_期末簡報.pptx"
SCRIPT_OUT = REPORTS_DIR / "presentation_script.md"

# Restrained Editorial Botanical Palette (NO neon, NO gradients, NO emojis)
BG_PAPER = RGBColor(0xF8, 0xF7, 0xF3)
INK_DARK = RGBColor(0x1F, 0x24, 0x21)
INK_MID = RGBColor(0x52, 0x5B, 0x56)
INK_LIGHT = RGBColor(0x7E, 0x87, 0x82)
PINE = RGBColor(0x28, 0x4B, 0x3A)
PINE_SOFT = RGBColor(0xE6, 0xEE, 0xE9)
STONE_BG = RGBColor(0xEF, 0xED, 0xE5)
LINE_SUBTLE = RGBColor(0xD5, 0xD2, 0xC8)
BRICK_RED = RGBColor(0xA6, 0x34, 0x34)
RED_SOFT = RGBColor(0xF7, 0xE8, 0xE8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT_ZH = "微軟正黑體"
TOTAL_SLIDES = 12


def set_slide_bg(slide, color: RGBColor = BG_PAPER) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, left, top, width, height, fill_color=None, line_color=None, line_pt=0.75):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    if fill_color is not None:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill_color
    else:
        shape.fill.background()
    if line_color is not None:
        shape.line.color.rgb = line_color
        shape.line.width = Pt(line_pt)
    else:
        shape.line.fill.background()
    return shape


def add_text(
    slide,
    left,
    top,
    width,
    height,
    text: str,
    size: int = 16,
    bold: bool = False,
    color: RGBColor = INK_DARK,
    align=PP_ALIGN.LEFT,
    line_spacing: float = 1.25,
    font_name: str = FONT_ZH,
):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        run = p.add_run()
        run.text = line
        run.font.name = font_name
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
    return tb


def add_bullets(
    slide,
    left,
    top,
    width,
    height,
    items: list[tuple[str, str]],
    title_size: int = 15,
    body_size: int = 14,
    space_after: int = 10,
    accent: RGBColor = PINE,
):
    """Add clean typographic bullet points with bold lead-in phrases (no generic clipart)."""
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)

    for idx, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = 1.28

        r_mark = p.add_run()
        r_mark.text = "▪  "
        r_mark.font.name = FONT_ZH
        r_mark.font.size = Pt(title_size - 1)
        r_mark.font.bold = True
        r_mark.font.color.rgb = accent

        if lead:
            r_lead = p.add_run()
            r_lead.text = lead + ("：" if body else "")
            r_lead.font.name = FONT_ZH
            r_lead.font.size = Pt(title_size)
            r_lead.font.bold = True
            r_lead.font.color.rgb = INK_DARK

        if body:
            r_body = p.add_run()
            r_body.text = body
            r_body.font.name = FONT_ZH
            r_body.font.size = Pt(body_size)
            r_body.font.bold = False
            r_body.font.color.rgb = INK_MID
    return tb


def add_header_footer(slide, section_tag: str, title: str, page_num: int, subtitle: str = "") -> None:
    set_slide_bg(slide, BG_PAPER)
    # Top slim accent bar
    add_rect(slide, Inches(0.75), Inches(0.42), Inches(0.45), Inches(0.05), fill_color=PINE)
    add_text(slide, Inches(1.30), Inches(0.32), Inches(6.0), Inches(0.3), section_tag, size=11, bold=True, color=PINE)
    add_text(slide, Inches(0.75), Inches(0.66), Inches(11.8), Inches(0.55), title, size=27, bold=True, color=INK_DARK)
    if subtitle:
        add_text(slide, Inches(0.75), Inches(1.22), Inches(11.8), Inches(0.35), subtitle, size=13, color=INK_MID)
        rule_y = Inches(1.62)
    else:
        rule_y = Inches(1.30)
    add_rect(slide, Inches(0.75), rule_y, Inches(11.83), Inches(0.015), fill_color=LINE_SUBTLE)

    # Clean footer
    add_rect(slide, Inches(0.75), Inches(6.98), Inches(11.83), Inches(0.012), fill_color=LINE_SUBTLE)
    add_text(
        slide,
        Inches(0.75),
        Inches(7.04),
        Inches(8.5),
        Inches(0.3),
        "AI 辨識台灣的植物 — 軟體工程學系期末專案",
        size=10,
        color=INK_LIGHT,
    )
    add_text(
        slide,
        Inches(11.2),
        Inches(7.04),
        Inches(1.38),
        Inches(0.3),
        f"{page_num:02d} / {TOTAL_SLIDES:02d}",
        size=10,
        bold=True,
        color=INK_MID,
        align=PP_ALIGN.RIGHT,
    )


def style_table_cell(cell, text: str, size: int = 12, bold: bool = False, color: RGBColor = INK_DARK, fill=None, align=PP_ALIGN.LEFT):
    if fill is not None:
        cell.fill.solid()
        cell.fill.fore_color.rgb = fill
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.margin_left = Inches(0.10)
    cell.margin_right = Inches(0.10)
    cell.margin_top = Inches(0.06)
    cell.margin_bottom = Inches(0.06)
    tf = cell.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = 1.15
    run = p.add_run()
    run.text = text
    run.font.name = FONT_ZH
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def add_notes(slide, speaker: str, duration: str, notes_text: str, script_log: list[dict], page_num: int, title: str) -> None:
    notes_slide = slide.notes_slide
    tf = notes_slide.notes_text_frame
    tf.text = f"[{speaker}｜約 {duration}]\n\n{notes_text.strip()}"
    script_log.append(
        {
            "page": page_num,
            "title": title,
            "speaker": speaker,
            "duration": duration,
            "text": notes_text.strip(),
        }
    )


def build_deck() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    script_log: list[dict] = []

    # =========================================================================
    # SLIDE 1: Cover (Editorial asymmetric layout)
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1, BG_PAPER)
    # Right solid pine vertical strip
    add_rect(s1, Inches(9.55), Inches(0), Inches(3.783), Inches(7.5), fill_color=PINE)
    # Thin accent lines on the pine strip
    add_rect(s1, Inches(10.05), Inches(1.2), Inches(2.7), Inches(0.02), fill_color=RGBColor(0x6D, 0x8F, 0x7D))
    add_text(
        s1,
        Inches(10.05),
        Inches(1.45),
        Inches(2.8),
        Inches(4.8),
        "核心系統規格\n\n8 種台灣常見植物\n（含姑婆芋、咬人貓）\n\n雙模型純離線推論\nEfficientNet-B0 v2\nMobileNetV2 葉片健康\n\n1,600 筆 CC 授權資料\n自動清除 EXIF / GPS",
        size=13,
        color=RGBColor(0xE8, 0xEF, 0xEB),
        line_spacing=1.42,
    )
    add_rect(s1, Inches(10.05), Inches(6.25), Inches(2.7), Inches(0.02), fill_color=RGBColor(0x6D, 0x8F, 0x7D))
    add_text(s1, Inches(10.05), Inches(6.42), Inches(2.8), Inches(0.45), "github.com/turkceqian-hub/AI-Ethics", size=10, color=RGBColor(0xC2, 0xD3, 0xC9))

    # Left editorial title block
    add_rect(s1, Inches(0.95), Inches(1.35), Inches(0.75), Inches(0.06), fill_color=PINE)
    add_text(s1, Inches(0.95), Inches(1.58), Inches(7.8), Inches(0.4), "軟體工程學系 期末專題成果報告", size=14, bold=True, color=PINE)
    add_text(s1, Inches(0.95), Inches(2.15), Inches(8.1), Inches(1.7), "AI 辨識台灣的植物\n離線雙模型系統與倫理實作", size=38, bold=True, color=INK_DARK, line_spacing=1.2)
    add_text(
        s1,
        Inches(0.95),
        Inches(4.05),
        Inches(7.8),
        Inches(0.8),
        "從小樣本過擬合修正到 88.1% Top-1 / 98.4% Top-3 準確率，\n並將隱私去定位與有毒植物防誤判直接寫入系統架構。",
        size=15,
        color=INK_MID,
        line_spacing=1.35,
    )
    add_rect(s1, Inches(0.95), Inches(5.30), Inches(7.8), Inches(0.015), fill_color=LINE_SUBTLE)
    add_text(
        s1,
        Inches(0.95),
        Inches(5.55),
        Inches(7.8),
        Inches(1.1),
        "組員：軟工一  411577014  趙欣儀\n          軟工一  411577037  范欣倚",
        size=16,
        bold=True,
        color=INK_DARK,
        line_spacing=1.5,
    )
    add_notes(
        s1,
        "講者 A（趙欣儀）",
        "30 秒",
        """老師、各位同學大家好，我們是軟工一的趙欣儀跟范欣倚。
我們這次的期末專案題目是《AI 辨識台灣的植物》。
除了把植物種類跟葉片健康辨識做出來之外，我們這次特別著重兩件事：第一是實際做完一輪 v1 到 v2 的模型準確率優化，把 Top-1 從 66.9% 拉到 88.1%；第二是把我們企劃書裡討論的隱私跟有毒植物誤判風險，真的寫成程式碼放進系統裡面。
前半段由我來介紹選題、資料處理跟系統架構，後半段的模型數據、錯誤分析跟現場 Demo 會交給范欣倚。""",
        script_log,
        1,
        "封面：AI 辨識台灣的植物",
    )

    # =========================================================================
    # SLIDE 2: Problem Framing & Scope Decision
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    add_header_footer(s2, "01 / 專案動機與範圍收斂", "為什麼不能直接辨識「全部台灣植物」？", 2, "企劃書實作落地的第一個工程取捨：聚焦代表性子集，先做準、做安全")

    # Left key metric callouts
    add_rect(s2, Inches(0.75), Inches(1.95), Inches(4.2), Inches(1.5), fill_color=STONE_BG, line_color=LINE_SUBTLE)
    add_text(s2, Inches(0.98), Inches(2.08), Inches(3.8), Inches(0.65), "4,000+ 種", size=34, bold=True, color=PINE)
    add_text(s2, Inches(0.98), Inches(2.78), Inches(3.8), Inches(0.55), "台灣原生與歸化維管束植物總數\n若無收斂範圍，期末專案無法湊齊合法樣本", size=12, color=INK_MID)

    add_rect(s2, Inches(0.75), Inches(3.70), Inches(4.2), Inches(1.5), fill_color=PINE_SOFT, line_color=PINE)
    add_text(s2, Inches(0.98), Inches(3.83), Inches(3.8), Inches(0.65), "8 種精選物種", size=34, bold=True, color=PINE)
    add_text(s2, Inches(0.98), Inches(4.53), Inches(3.8), Inches(0.55), "5 種校園／行道常見樹 ＋ 3 種登山安全對照組\n模組化設計，未來可直接擴增類別", size=12, color=INK_DARK)

    add_rect(s2, Inches(0.75), Inches(5.45), Inches(4.2), Inches(1.2), fill_color=RED_SOFT, line_color=BRICK_RED)
    add_text(s2, Inches(0.98), Inches(5.58), Inches(3.8), Inches(0.35), "核心安全命題", size=14, bold=True, color=BRICK_RED)
    add_text(s2, Inches(0.98), Inches(5.95), Inches(3.8), Inches(0.6), "納入「姑婆芋 vs. 芋頭」與「咬人貓」，\n正面驗證有毒植物誤判防禦機制。", size=12, color=INK_DARK)

    # Right bullet breakdown
    add_text(s2, Inches(5.35), Inches(1.95), Inches(7.2), Inches(0.4), "使用情境與三大核心任務", size=18, bold=True, color=INK_DARK)
    add_bullets(
        s2,
        Inches(5.35),
        Inches(2.48),
        Inches(7.2),
        Inches(4.2),
        [
            ("戶外與校園探索情境", "登山健行、校園植物觀察與自然教學；山區常無網路訊號，因此採「100% 本地離線推論」設計。"),
            ("任務一：物種辨識", "輸入植物照片後輸出 Top-3 候選物種與信心分數，避免單一答案誤導。"),
            ("任務二：葉片健康初檢", "獨立訓練第二套輕量二分類模型，初步區分健康葉片與枯黃／病斑異常。"),
            ("任務三：安全與圖鑑檢索", "串接人工核對的台灣植物結構化知識庫（plants.json），零幻覺呈現特徵、環境與毒性警示。"),
        ],
        title_size=15,
        body_size=14,
        space_after=16,
    )
    add_notes(
        s2,
        "講者 A（趙欣儀）",
        "45 秒",
        """一開始在定題目的時候，我們想做「AI 辨識台灣的植物」，但查完資料發現台灣光是維管束植物就有四、五千種。如果全部硬做，大一期末不但資料收不齊，模型準確率也會很差。
所以我們做的第一個軟體工程取捨，就是先把範圍收斂成 8 種最具代表性的台灣常見植物：包含校園和路邊最常見的 5 種樹，再加上台灣野外最常誤食中毒的「姑婆芋跟芋頭」這組對照，還有登山步道常見的「咬人貓」。
另外考量到爬山常常沒訊號，我們決定不依賴雲端付費 API，直接做成兩套自訓模型都能在本機 100% 離線運作的系統。""",
        script_log,
        2,
        "專案動機與範圍收斂",
    )

    # =========================================================================
    # SLIDE 3: 8 Target Species & Risk Matrix
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    add_header_footer(s3, "02 / 收錄物種與風險分級", "台灣常見 8 種植物清單與安全標籤", 3, "兼顧校園可及性、外觀易混淆挑戰與野外安全警示需求")

    rows, cols = 9, 5
    tbl_shape = s3.shapes.add_table(rows, cols, Inches(0.75), Inches(1.85), Inches(11.83), Inches(4.85))
    tbl = tbl_shape.table
    col_widths = [Inches(1.55), Inches(2.55), Inches(1.75), Inches(1.95), Inches(4.03)]
    for i, w in enumerate(col_widths):
        tbl.columns[i].width = w

    headers = ["中文名稱", "學名", "風險分級", "主要視覺挑戰", "選入原因與安全備註"]
    for j, h in enumerate(headers):
        style_table_cell(tbl.cell(0, j), h, size=13, bold=True, color=WHITE, fill=PINE)

    species_rows = [
        ("台灣欒樹", "Koelreuteria elegans", "一般觀賞", "四季花果色差大", "台灣特有行道樹，校園常見", False),
        ("樟樹", "Camphora officinarum", "留意勿食", "與榕樹樹形相近", "台灣原生代表樹，含樟腦成分", False),
        ("榕樹", "Ficus microcarpa", "汁液微刺激", "常綠遠景易混樟樹", "公園校園最普及，具氣生根", False),
        ("鳳凰木", "Delonix regia", "種子微毒", "非花季為羽狀綠葉", "畢業季紅花地標，花與種子不可食", False),
        ("九重葛", "Bougainvillea spp.", "枝條具刺", "無花時僅剩綠葉", "多色紙質苞片，常見圍牆灌木", False),
        ("姑婆芋", "Alocasia odora", "高風險劇毒", "葉形與芋頭極相似", "全株含草酸鈣針晶，嚴禁食用或包食物", True),
        ("芋頭", "Colocasia esculenta", "可食（需煮熟）", "與姑婆芋核心對照", "驗證防誤判紅框警示與滴水分辨教學", False),
        ("咬人貓", "Urtica thunbergiana", "高風險劇痛", "林下雜草背景複雜", "登山步道常見，焮毛刺痛嚴禁徒手碰觸", True),
    ]
    for r_idx, (zh, sci, risk, chal, note, is_toxic) in enumerate(species_rows, start=1):
        bg = RED_SOFT if is_toxic else (WHITE if r_idx % 2 == 1 else STONE_BG)
        risk_color = BRICK_RED if is_toxic else INK_DARK
        style_table_cell(tbl.cell(r_idx, 0), zh, size=13, bold=True, color=risk_color, fill=bg)
        style_table_cell(tbl.cell(r_idx, 1), sci, size=11, bold=False, color=INK_MID, fill=bg)
        style_table_cell(tbl.cell(r_idx, 2), risk, size=12, bold=is_toxic, color=risk_color, fill=bg)
        style_table_cell(tbl.cell(r_idx, 3), chal, size=12, bold=False, color=INK_DARK, fill=bg)
        style_table_cell(tbl.cell(r_idx, 4), note, size=12, bold=False, color=INK_MID, fill=bg)

    add_notes(
        s3,
        "講者 A（趙欣儀）",
        "40 秒",
        """這張表是我們收錄的 8 種植物。前 5 種台灣欒樹、樟樹、榕樹、鳳凰木、九重葛，都是台灣平地和校園最常見的樹種。
後面三種是這次的設計重點：紅字標起來的「姑婆芋」全株劇毒，跟第 7 種「芋頭」外觀非常像，食藥署幾乎每年都在宣導不要誤食；第 8 種「咬人貓」則是台灣中低海拔登山步道最常讓人不小心碰到、會劇烈刺痛的植物。
這樣的設計讓我們的模型不只有簡單分辨組，也有真的會考驗演算法跟安全機制的困難組。""",
        script_log,
        3,
        "台灣常見 8 種植物清單",
    )

    # =========================================================================
    # SLIDE 4: Data Pipeline & Licensing Ethics
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    add_header_footer(s4, "03 / 資料工程與授權合規", "從「去問圖鑑網站」改為可稽核的開放授權管線", 4, "實作過程中主動修正原企劃的版權與樣本數風險")

    # 4 horizontal process cards (clean flat boxes, no drop shadow)
    steps_data = [
        ("01  合法資料蒐集", "改用 iNaturalist API\n嚴格限定 CC0 / CC-BY / CC-BY-NC\n台灣區優先，每類 200 張\n共 1,600 張合法影像"),
        ("02  自動化授權稽核", "下載同步寫入 CSV 清冊\ndataset_licenses.csv\n逐筆記錄作者、觀測網址\n與創用 CC 授權條款"),
        ("03  防洩漏 70/15/15", "先 MD5 去重與壞檔檢查\n再依 observation_id 分組\n同株連拍不跨訓練與測試集\n避免模型靠背景作弊"),
        ("04  差異化資料增強", "物種模型：旋轉、裁切、隨機遮擋\n葉片健康模型：刻意關閉\n色相與大幅亮度調整，\n防止把健康綠葉調成枯黃葉"),
    ]
    card_w = Inches(2.78)
    gap = Inches(0.236)
    for idx, (head, desc) in enumerate(steps_data):
        x = Inches(0.75) + idx * (card_w + gap)
        add_rect(s4, x, Inches(1.95), card_w, Inches(2.95), fill_color=WHITE, line_color=LINE_SUBTLE, line_pt=1.0)
        add_rect(s4, x, Inches(1.95), card_w, Inches(0.08), fill_color=PINE)
        add_text(s4, x + Inches(0.16), Inches(2.18), card_w - Inches(0.32), Inches(0.4), head, size=15, bold=True, color=PINE)
        add_text(s4, x + Inches(0.16), Inches(2.68), card_w - Inches(0.32), Inches(2.05), desc, size=13, color=INK_DARK, line_spacing=1.35)

    # Bottom takeaway callout
    add_rect(s4, Inches(0.75), Inches(5.22), Inches(11.83), Inches(1.45), fill_color=STONE_BG, line_color=LINE_SUBTLE)
    add_text(s4, Inches(1.0), Inches(5.36), Inches(11.3), Inches(0.35), "原企劃書的兩項實作修正（工程反思）", size=14, bold=True, color=INK_DARK)
    add_text(
        s4,
        Inches(1.0),
        Inches(5.74),
        Inches(11.3),
        Inches(0.85),
        "1. 授權修正：原企劃欲詢問景觀植物網站，但該類圖鑑每種僅 2–5 張且無明確開源授權；改以 iNaturalist 開放影像訓練，原圖鑑網改作文字知識查核來源。\n"
        "2. 葉片健康資料來源：改採公開戶外資料集 AI-Lab-Makerere/beans（真實農田背景之健康／斑點／鏽病葉片）訓練獨立二分類模型。",
        size=12.5,
        color=INK_MID,
        line_spacing=1.35,
    )
    add_notes(
        s4,
        "講者 A（趙欣儀）",
        "55 秒",
        """資料來源是我們實作時做過最大調整的地方。原本企劃書寫說想去問台灣圖鑑網站能不能用，但實際檢查後發現，圖鑑網站每種植物只有三五張照片，根本不夠訓練，而且授權不明確。
為了遵守我們自己寫的「不使用未經授權圖片」原則，我們寫了程式串接 iNaturalist 官方 API，只抓有標示 CC0、CC-BY 開放授權的台灣植物照片，每類抓 200 張，同時自動把 1,600 張圖的作者跟網址記錄在 dataset_licenses.csv 裡。
切分 70、15、15 時，我們特別依觀測編號分組，確保同一株植物的連拍不會同時出現在訓練集跟測試集，避免資料洩漏。
另外在葉片健康模型的前處理上，我們刻意關掉亮度跟色相的資料增強，因為實作時想到如果亂調顏色，可能會把健康的綠葉調成枯黃葉，反而誤導模型。""",
        script_log,
        4,
        "資料工程與授權合規",
    )

    # =========================================================================
    # SLIDE 5: System Architecture (Pure Local Offline)
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    add_header_footer(s5, "04 / 系統架構設計", "模組化純本地離線架構（零雲端上傳）", 5, "以 Python + PyTorch + Streamlit 實作，下載至任何電腦皆可離線執行")

    # Clean handmade architectural flow diagram (5 blocks + arrows)
    box_y = Inches(2.25)
    box_h = Inches(2.15)
    blocks = [
        ("1. 使用者介面\napp.py", "上傳照片或\n相機即時拍攝\n支援跨電腦一鍵啟動", WHITE, LINE_SUBTLE, INK_DARK),
        ("2. 隱私前處理\nprivacy.py", "記憶體內重繪\n自動剝除 EXIF\n與 GPS 座標\n原圖不存硬碟", PINE_SOFT, PINE, PINE),
        ("3. 雙模型推論\npredictor.py", "模型 A：8 類物種\nEfficientNet-B0\n模型 B：葉片健康\nMobileNetV2", WHITE, PINE, INK_DARK),
        ("4. 安全規則引擎\nsafety.py", "信心 < 60% 拒答\nTop-3 含姑婆芋\n或咬人貓即\n強制紅框警告", RED_SOFT, BRICK_RED, BRICK_RED),
        ("5. 在地知識庫\nplants.json", "結構化百科卡片\n易混淆分辨口訣\n本地關鍵字查詢\n零 AI 幻覺風險", STONE_BG, LINE_SUBTLE, INK_DARK),
    ]
    bw = Inches(2.08)
    arrow_w = Inches(0.35)
    for idx, (title_txt, body_txt, bg_c, bd_c, hd_c) in enumerate(blocks):
        x = Inches(0.75) + idx * (bw + arrow_w)
        add_rect(s5, x, box_y, bw, box_h, fill_color=bg_c, line_color=bd_c, line_pt=1.2)
        add_text(s5, x + Inches(0.10), box_y + Inches(0.14), bw - Inches(0.20), Inches(0.62), title_txt, size=13, bold=True, color=hd_c, align=PP_ALIGN.CENTER)
        add_rect(s5, x + Inches(0.20), box_y + Inches(0.80), bw - Inches(0.40), Inches(0.012), fill_color=bd_c)
        add_text(s5, x + Inches(0.10), box_y + Inches(0.92), bw - Inches(0.20), Inches(1.12), body_txt, size=11.5, color=INK_MID, align=PP_ALIGN.CENTER, line_spacing=1.3)
        if idx < len(blocks) - 1:
            add_text(s5, x + bw, box_y + Inches(0.82), arrow_w, Inches(0.4), "→", size=20, bold=True, color=PINE, align=PP_ALIGN.CENTER)

    # Bottom engineering highlights (3 neat columns without heavy boxes)
    add_rect(s5, Inches(0.75), Inches(4.85), Inches(11.83), Inches(0.015), fill_color=LINE_SUBTLE)
    highlights = [
        ("輕量跨平台部署", "兩套模型權重合計約 24 MB（15.6 MB + 8.7 MB），直接收錄於 GitHub，附 Windows / Mac 一鍵啟動腳本，教室斷網亦可 Demo。"),
        ("雙任務解耦設計", "將「物種分類」與「葉片健康」拆成兩套獨立模型，避免類別組合爆炸，並允許各自使用最佳前處理策略。"),
        ("自動化單元測試", "撰寫 tests/test_core.py 驗證 GPS EXIF 注入清除、有毒種排第 2 名升級紅框、低信心拒答等 5 項核心邏輯。"),
    ]
    for idx, (h_t, h_b) in enumerate(highlights):
        x = Inches(0.75) + idx * Inches(4.05)
        add_text(s5, x, Inches(5.05), Inches(3.75), Inches(0.35), h_t, size=14, bold=True, color=PINE)
        add_text(s5, x, Inches(5.43), Inches(3.75), Inches(1.3), h_b, size=12.5, color=INK_MID, line_spacing=1.35)

    add_notes(
        s5,
        "講者 A（趙欣儀）",
        "50 秒",
        """這是我們的系統架構，總共分成五個模組。
使用者上傳照片後，第一步一定會先經過 privacy.py，在記憶體裡重新建立影像、把 GPS 定位跟手機型號等 EXIF 全部剝除，原圖完全不寫進硬碟。
接著送到 predictor.py，同時跑物種分類跟葉片健康兩套 PyTorch 模型。
拿到機率之後，不會直接印出來，而是先經過 safety.py 安全規則引擎：如果最高信心低於 60%，就提示無法確定；只要前 3 名候選裡出現姑婆芋或咬人貓，就算它只排第 2 名，系統也會直接跳紅框警告。
最後從人工核對過的 plants.json 顯示特徵跟分辨方法。另外我們也寫了 5 個自動化單元測試，確保隱私跟安全規則真的有運作。
接下來模型的訓練過程、數據結果跟錯誤分析，交給范欣倚來說明。""",
        script_log,
        5,
        "系統架構設計",
    )

    # =========================================================================
    # SLIDE 6: Model Iteration v1 -> v2 (Headline Quantitative Results)
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    add_header_footer(s6, "05 / 模型訓練與迭代優化", "v1 到 v2 準確率優化：Top-1 提升 +21.1%", 6, "以實驗數據驅動改進，在 243 張未見過之台灣戶外照片上驗證")

    # 4 crisp KPI blocks on top
    kpis = [
        ("88.07%", "v2 物種 Top-1 準確率", "較 v1 (66.94%) +21.1%", PINE),
        ("98.35%", "v2 物種 Top-3 準確率", "正確物種幾乎必進前 3 候選", PINE),
        ("100% / 90.3%", "咬人貓 / 姑婆芋 Recall", "高風險有毒物種高檢出率", BRICK_RED),
        ("98.44%", "葉片健康測試集準確率", "Macro F1 達 98.23%", PINE),
    ]
    kw = Inches(2.78)
    for idx, (num, label, sub, col) in enumerate(kpis):
        x = Inches(0.75) + idx * (kw + Inches(0.236))
        add_rect(s6, x, Inches(1.88), kw, Inches(1.52), fill_color=WHITE, line_color=LINE_SUBTLE)
        add_text(s6, x + Inches(0.16), Inches(1.98), kw - Inches(0.32), Inches(0.65), num, size=30, bold=True, color=col)
        add_text(s6, x + Inches(0.16), Inches(2.68), kw - Inches(0.32), Inches(0.30), label, size=13, bold=True, color=INK_DARK)
        add_text(s6, x + Inches(0.16), Inches(2.98), kw - Inches(0.32), Inches(0.32), sub, size=11, color=INK_MID)

    # Clean v1 vs v2 comparison table
    t6_shape = s6.shapes.add_table(5, 3, Inches(0.75), Inches(3.68), Inches(11.83), Inches(2.95))
    t6 = t6_shape.table
    t6.columns[0].width = Inches(2.4)
    t6.columns[1].width = Inches(4.4)
    t6.columns[2].width = Inches(5.03)
    for j, h in enumerate(["改進面向", "v1 初版（基準實驗）", "v2 優化版（正式部署模型）"]):
        style_table_cell(t6.cell(0, j), h, size=13, bold=True, color=WHITE, fill=PINE)

    comp_rows = [
        ("資料規模", "每類 100 張（測試集 121 張）", "擴充 2 倍至每類 200 張（測試集 243 張），緩解小樣本過擬合"),
        ("模型架構", "MobileNetV2（僅微調最後 4 個區塊）", "EfficientNet-B0（15.6 MB，細粒度葉脈紋理擷取力更強）"),
        ("訓練策略", "單階段 15 輪，Dropout 0.3 / LS 0.05", "兩階段微調（3 輪暖身＋15 輪全網分層微調）＋ Dropout 0.4 ＋ RandomErasing"),
        ("推論與測試結果", "Top-1 66.94% ｜ Top-3 91.74% ｜ F1 67.75%", "導入 2-View TTA：Top-1 88.07% ｜ Top-3 98.35% ｜ F1 88.02%"),
    ]
    for r_i, (a, b, c) in enumerate(comp_rows, start=1):
        bg = WHITE if r_i % 2 == 1 else STONE_BG
        style_table_cell(t6.cell(r_i, 0), a, size=12.5, bold=True, color=INK_DARK, fill=bg)
        style_table_cell(t6.cell(r_i, 1), b, size=12, color=INK_MID, fill=bg)
        style_table_cell(t6.cell(r_i, 2), c, size=12, bold=(r_i == 4), color=PINE if r_i == 4 else INK_DARK, fill=PINE_SOFT if r_i == 4 else bg)

    add_notes(
        s6,
        "講者 B（范欣倚）",
        "55 秒",
        """大家好，接下來由我報告模型訓練與實驗數據。
我們不是只訓一版就結束，而是實際做了一次從 v1 到 v2 的工程迭代。
在 v1 版我們用每類 100 張照片加上 MobileNetV2，獨立測試集的 Top-1 準確率只有 66.94%，雖然 Top-3 有 91.7%，但我們看訓練曲線發現有明顯的小樣本過擬合。
所以我們針對問題設計了 v2：第一，把每類資料加倍到 200 張；第二，把模型換成權重只有 15.6 MB、但更擅長抓葉脈細節的 EfficientNet-B0；第三，改成兩階段微調，前 3 輪先凍住骨幹暖身分類頭，第 4 輪才解凍全網路用較低學習率微調，並加強 Dropout 跟 RandomErasing；最後在測試時加上水平翻轉 TTA。
結果在 243 張未見過的戶外測試圖上，Top-1 直接從 66.94% 跳到 88.07%，Top-3 達到 98.35%，咬人貓更是 30 張全中拿到 100% Recall。""",
        script_log,
        6,
        "v1 到 v2 準確率優化",
    )

    # =========================================================================
    # SLIDE 7: Training Curve Analysis (Real Image)
    # =========================================================================
    s7 = prs.slides.add_slide(blank)
    add_header_footer(s7, "06 / 訓練收斂與防過擬合驗證", "v2 兩階段微調訓練曲線（EfficientNet-B0）", 7, "虛線處為第 4 輪 Stage 2 解凍點，驗證損失平穩下降且未出現過擬合反彈")

    # Embed real species_training_curve.png (1725x630 -> aspect 2.738)
    curve_path = REPORTS_DIR / "species_training_curve.png"
    add_rect(s7, Inches(0.85), Inches(1.82), Inches(11.63), Inches(4.02), fill_color=WHITE, line_color=LINE_SUBTLE)
    s7.shapes.add_picture(str(curve_path), Inches(1.15), Inches(1.92), width=Inches(11.03))

    # Crisp 3-point bottom diagnosis
    diag = [
        ("Stage 1 暖身（Epoch 1–3）", "凍結預訓練特徵層，先穩定分類頭權重，驗證準確率快速爬升至約 60%。"),
        ("Stage 2 解凍（Epoch 4–18）", "以分層學習率解凍全網路，Val Loss 由 1.42 穩定收斂至 0.89，未見過擬合回升。"),
        ("Best Checkpoint 機制", "全程自動保存驗證集最高分權重，避免後期微幅波動影響最終模型表現。"),
    ]
    for idx, (dt, db) in enumerate(diag):
        x = Inches(0.85) + idx * Inches(3.98)
        add_text(s7, x, Inches(6.00), Inches(3.75), Inches(0.3), dt, size=13, bold=True, color=PINE)
        add_text(s7, x, Inches(6.30), Inches(3.75), Inches(0.62), db, size=11.5, color=INK_MID, line_spacing=1.28)

    add_notes(
        s7,
        "講者 B（范欣倚）",
        "40 秒",
        """這張是 v2 實際跑出來的訓練與驗證曲線。
可以看到左邊 Loss 圖在虛線也就是第 4 輪解凍之後，橘色的驗證集 Loss 從 1.42 一路平滑降到 0.89 左右，後面十幾輪都維持平坦、完全沒有往上反彈。
跟 v1 當時第 2 輪後驗證 Loss 就卡死不動相比，這證明擴充資料量跟加上 Dropout 0.4、Label Smoothing 0.1 確實有效抑制了過擬合。而且程式一樣有加上 Best Checkpoint 機制，永遠只保留驗證表現最好的那一輪權重。""",
        script_log,
        7,
        "v2 訓練收斂曲線",
    )

    # =========================================================================
    # SLIDE 8: Confusion Matrix (Real 8x8 Image + Insights)
    # =========================================================================
    s8 = prs.slides.add_slide(blank)
    add_header_footer(s8, "07 / 混淆矩陣分析", "8×8 測試集混淆矩陣：辨識強項與剩餘混淆熱點", 8, "獨立測試集共 243 張未見過照片，總錯誤由 33.1% 降至 11.9%（29 張）")

    # Left: real confusion_matrix.png (1275x1050 -> aspect 1.214, height 4.95 -> width 6.01)
    cm_path = REPORTS_DIR / "confusion_matrix.png"
    add_rect(s8, Inches(0.75), Inches(1.82), Inches(6.30), Inches(5.00), fill_color=WHITE, line_color=LINE_SUBTLE)
    s8.shapes.add_picture(str(cm_path), Inches(0.90), Inches(1.88), height=Inches(4.88))

    # Right: 4 sharp data-driven observations
    add_text(s8, Inches(7.35), Inches(1.88), Inches(5.2), Inches(0.38), "關鍵數據判讀", size=17, bold=True, color=INK_DARK)
    add_bullets(
        s8,
        Inches(7.35),
        Inches(2.38),
        Inches(5.2),
        Inches(4.4),
        [
            ("咬人貓 30 / 30（100%）", "重鋸齒葉緣與焮毛紋理特徵被 EfficientNet-B0 完整掌握，零漏報。"),
            ("姑婆芋 vs. 芋頭大幅改善", "芋頭誤判成姑婆芋從 v1 的 5 張降至僅 1 張（29/31 正確）；姑婆芋 28/31 正確。"),
            ("最大剩餘混淆：樟樹 vs. 榕樹", "樟樹 5 張判成榕樹、3 張判成鳳凰木；榕樹 4 張判成鳳凰木，主因皆為公園遠拍大樹樹冠。"),
            ("僅存 1 筆姑婆芋誤判為芋頭", "此單一案例證明即使 88% 準確率仍存在漏報風險，系統必須強制搭配 Top-3 警示與人工分辨指引。"),
        ],
        title_size=14,
        body_size=13,
        space_after=14,
    )

    add_notes(
        s8,
        "講者 B（范欣倚）",
        "50 秒",
        """左邊是 v2 在 243 張獨立測試集上的 8×8 混淆矩陣，對角線越深代表辨識越準。
我們抓出四個重點：
第一，咬人貓 30 張全部答對，拿到 100%；鳳凰木跟芋頭也都是 31 張答對 29 張。
第二，我們最在意的「姑婆芋跟芋頭」對照組，v1 時有 5 張芋頭被誤認成姑婆芋，v2 降到只剩 1 張。
第三，目前模型最容易混在一起的是樟樹、榕樹跟鳳凰木，下一頁的錯誤圖鑑會直接看到原因。
第四，姑婆芋雖然 31 張對了 28 張，但還是有 1 張被誤判成芋頭——這正是我們在 AI 倫理章節最想強調的：只要模型準確率不是 100%，就絕不能把 AI 輸出當作野外採食的依據，所以系統才一定要設計紅框警告跟滴水分辨教學。""",
        script_log,
        8,
        "8x8 混淆矩陣分析",
    )

    # =========================================================================
    # SLIDE 9: Real Error Analysis Grid (Actual Misclassified Samples!)
    # =========================================================================
    s9 = prs.slides.add_slide(blank)
    add_header_footer(s9, "08 / 錯誤案例實證分析", "從錯誤圖鑑看見真實世界的 4 種失敗原因", 9, "實際檢視測試集誤判影像，而非紙上談兵")

    # Left: real error_analysis_grid.png (1664x1768 -> aspect 0.941, height 4.95 -> width 4.66)
    err_path = REPORTS_DIR / "error_analysis_grid.png"
    add_rect(s9, Inches(0.75), Inches(1.82), Inches(5.00), Inches(5.02), fill_color=WHITE, line_color=LINE_SUBTLE)
    s9.shapes.add_picture(str(err_path), Inches(0.92), Inches(1.87), height=Inches(4.92))

    # Right: concrete findings directly matching the visible photos!
    add_text(s9, Inches(6.05), Inches(1.88), Inches(6.5), Inches(0.38), "實測誤判歸因（對照左側真實影像）", size=17, bold=True, color=INK_DARK)
    add_bullets(
        s9,
        Inches(6.05),
        Inches(2.38),
        Inches(6.5),
        Inches(3.45),
        [
            ("花季缺失（第 1 列左 3 張）", "三張誤判的九重葛皆「沒有彩色苞片」、只拍到綠葉，失去最具辨識度特徵後易與樟樹、榕樹混淆。"),
            ("遠景整株與逆光樹冠（第 1/2/4 列）", "公園遠拍大樹或逆光枝葉（樟樹、榕樹）失去葉脈細節，導致常綠喬木彼此誤判。"),
            ("上游開放資料雜訊（第 3 列最右）", "檢視圖鑑時意外抓到一張 iNaturalist 尚未轉檔完成的「Processing...」佔位圖（誤判信心僅 45%）。"),
            ("低信心門檻成功攔截多數錯誤", "圖中多張誤判信心介於 30%–54%，在實際上線系統中會直接觸發「< 60% 低信心拒答」並提示近拍重試。"),
        ],
        title_size=14,
        body_size=13,
        space_after=12,
    )
    add_rect(s9, Inches(6.05), Inches(5.92), Inches(6.50), Inches(0.90), fill_color=PINE_SOFT, line_color=PINE)
    add_text(
        s9,
        Inches(6.22),
        Inches(6.02),
        Inches(6.16),
        Inches(0.72),
        "工程啟發：未來資料清洗除了檢查壞檔，還應加入「佔位圖過濾（文字／低熵白底檢測）」，並於介面引導使用者近拍葉面與花朵。",
        size=12.5,
        bold=True,
        color=PINE,
        line_spacing=1.3,
    )

    add_notes(
        s9,
        "講者 B（范欣倚）",
        "55 秒",
        """這頁是我們覺得最有收穫的錯誤分析。我們把測試集裡真的猜錯的照片全部拼出來看，發現四個很真實的現象：
第一，最上面左邊三張都是九重葛，但剛好都沒開花、只拍到綠葉，少了彩色苞片之後模型很容易把它看成樟樹或榕樹。
第二，最右邊跟最下面那幾張都是公園裡遠遠拍一整棵樹，或是嚴重逆光，葉脈細節完全糊掉，所以樟樹、榕樹跟鳳凰木互相混淆。
第三，請大家看第三排最右邊那張白底寫著 Processing 的圖——我們在人工檢查錯誤圖鑑時，意外發現開放資料集裡竟然混進一張還沒轉檔完的佔位圖！這代表光靠程式檢查圖片能不能打開還不夠，未來要加一道低熵白底過濾。
第四，大家注意上面紅色括號的信心分數：30%、37%、45%、50%，非常多錯誤案例都低於 60%，代表我們系統設的 60% 低信心拒答門檻，真的有把大部分不可靠的判斷擋下來。""",
        script_log,
        9,
        "錯誤案例實證分析",
    )

    # =========================================================================
    # SLIDE 10: AI Ethics & Privacy Implemented in Code
    # =========================================================================
    s10 = prs.slides.add_slide(blank)
    add_header_footer(s10, "09 / AI 倫理與隱私落地", "不只停在口號：把四項倫理要求寫進程式碼", 10, "逐一對應原企劃書倫理章節與系統實際防禦實作")

    t10_shape = s10.shapes.add_table(5, 4, Inches(0.75), Inches(1.88), Inches(11.83), Inches(4.78))
    t10 = t10_shape.table
    for i, w in enumerate([Inches(1.85), Inches(2.95), Inches(4.25), Inches(2.78)]):
        t10.columns[i].width = w

    for j, h in enumerate(["倫理議題", "潛在風險", "本系統實際程式碼實作", "驗證方式"]):
        style_table_cell(t10.cell(0, j), h, size=13, bold=True, color=WHITE, fill=PINE)

    ethics_rows = [
        (
            "誤判與人身安全",
            "將有毒姑婆芋誤判為芋頭，或誤觸咬人貓導致中毒受傷",
            "safety.py 掃描全部 Top-3 候選：只要有毒物種進入前三名（不限第 1 名）即強制紅框警示並顯示滴水分辨口訣",
            "單元測試驗證姑婆芋排第 2 名仍觸發 Danger 警示",
        ),
        (
            "影像位置隱私",
            "手機實拍照片內嵌 GPS 座標與裝置型號，上傳雲端易洩漏行蹤",
            "100% 本機推論零上傳；privacy.py 於記憶體重建像素並剝除所有 EXIF / GPS，介面即時顯示移除項數，附一鍵清除鈕",
            "單元測試注入 GPS Tag 34853，確認清理後 EXIF 為 0",
        ),
        (
            "資料版權與偏誤",
            "擅自爬蟲圖鑑侵犯著作權；溫帶資料集不適用台灣植物",
            "全數採用台灣區優先之 iNaturalist 開放授權影像（CC0 / CC-BY / CC-BY-NC），自動產出 1,600 筆授權清冊並內嵌網頁透明頁",
            "data/dataset_licenses.csv 逐筆可查核來源網址",
        ),
        (
            "過度依賴與幻覺",
            "使用者盲信單一 AI 標籤，或外部生成式 AI 編造植物偏方療效",
            "移除外部自由生成 API，改採人工核對之結構化知識庫（零幻覺）；< 60% 主動拒答並常駐非專業鑑定免責聲明",
            "單元測試驗證低信心 (<60%) 觸發重拍提醒",
        ),
    ]
    for r_i, (a, b, c, d) in enumerate(ethics_rows, start=1):
        bg = WHITE if r_i % 2 == 1 else STONE_BG
        style_table_cell(t10.cell(r_i, 0), a, size=13, bold=True, color=BRICK_RED if r_i == 1 else PINE, fill=bg)
        style_table_cell(t10.cell(r_i, 1), b, size=12, color=INK_MID, fill=bg)
        style_table_cell(t10.cell(r_i, 2), c, size=12, color=INK_DARK, fill=bg)
        style_table_cell(t10.cell(r_i, 3), d, size=11.5, color=INK_MID, fill=bg)

    add_notes(
        s10,
        "講者 B（范欣倚）",
        "50 秒",
        """企劃書裡我們討論了很多 AI 倫理，這頁整理了我們怎麼把每一條倫理要求真的做成程式碼。
第一，誤判安全：safety.py 不是只看第一名，只要 Top-3 裡面任何一個是姑婆芋或咬人貓，系統就直接升級紅色高風險警告，並附上滴水測試三招分辨法。
第二，隱私保護：除了全離線不上傳雲端之外，privacy.py 還會把手機照片裡的 GPS 座標跟 EXIF 全部清掉，而且我們有寫單元測試注入假 GPS，確認清完之後 EXIF 長度是 0。
第三，授權透明：網頁第三個分頁直接公開 1,600 筆 iNaturalist 的 CC 授權清單。
第四，避免幻覺跟過度依賴：知識庫全由人工核對，不讓模型亂編藥效，信心不到 60% 也會主動請使用者重拍。""",
        script_log,
        10,
        "AI 倫理與隱私落地",
    )

    # =========================================================================
    # SLIDE 11: Literature Comparison (Real Verifiable Citations)
    # =========================================================================
    s11 = prs.slides.add_slide(blank)
    add_header_footer(s11, "10 / 文獻回顧與系統定位", "三代植物辨識技術比較與本專案借鏡", 11, "補齊完整學術出處，對照傳統特徵、深度學習 CNN 與多模態 VLM")

    t11_shape = s11.shapes.add_table(4, 5, Inches(0.75), Inches(1.88), Inches(11.83), Inches(3.85))
    t11 = t11_shape.table
    for i, w in enumerate([Inches(2.45), Inches(2.10), Inches(2.40), Inches(2.35), Inches(2.53)]):
        t11.columns[i].width = w

    for j, h in enumerate(["代表研究／系統", "核心技術", "主要優勢", "主要限制與倫理挑戰", "本專案設計借鏡"]):
        style_table_cell(t11.cell(0, j), h, size=12.5, bold=True, color=WHITE, fill=PINE)

    lit_rows = [
        (
            "Pl@ntNet\nJoly et al. (2014)\nEcological Informatics",
            "多部位視覺檢索 (CBIR)\n＋公民科學社群標註",
            "整合花、葉、果多部位，提供多候選物種交叉比對",
            "資料偏重歐美物種，冷門地區易出現地理長尾偏誤",
            "採用 Top-3 多候選顯示；限定並優先篩選台灣在地觀測影像",
        ),
        (
            "PlantVillage CNN\nMohanty et al. (2016)\nFrontiers in Plant Science",
            "深度卷積神經網路\n(AlexNet / GoogLeNet)",
            "實驗室白底葉片測試集準確率高達 99.35%",
            "移至真實戶外複雜背景時準確率驟降（Domain Shift）；黑箱難解釋",
            "直接使用真實野外背景照片訓練；搭配結構化特徵說明輔助使用者人工核對",
        ),
        (
            "AgroBench (VLM)\nShinoda et al. (2025)\nICCV 2025",
            "多模態視覺語言模型\n(GPT-4o / 開源 VLM)",
            "可直接以自然語言解釋病徵並進行互動問答",
            "Zero-shot 細粒度分類易誤判，且流暢文字易引發幻覺與過度信任",
            "以自訓專精分類模型確保在地物種準確率，並用人工核對知識庫消除幻覺",
        ),
    ]
    for r_i, row in enumerate(lit_rows, start=1):
        bg = WHITE if r_i % 2 == 1 else STONE_BG
        for c_i, val in enumerate(row):
            style_table_cell(
                t11.cell(r_i, c_i),
                val,
                size=11.5,
                bold=(c_i == 0),
                color=PINE if c_i == 4 else (INK_DARK if c_i in (0, 2) else INK_MID),
                fill=PINE_SOFT if c_i == 4 else bg,
            )

    add_rect(s11, Inches(0.75), Inches(5.95), Inches(11.83), Inches(0.82), fill_color=STONE_BG, line_color=LINE_SUBTLE)
    add_text(
        s11,
        Inches(1.0),
        Inches(6.08),
        Inches(11.3),
        Inches(0.58),
        "定位總結：相較於依賴雲端的大型 VLM，本專案選擇「輕量專精雙模型（EfficientNet-B0 + MobileNetV2）＋ 在地結構化知識庫」，\n在無網路的戶外情境下，以 24 MB 的體積兼顧高準確率、零幻覺與完整隱私保護。",
        size=12.5,
        bold=True,
        color=INK_DARK,
        line_spacing=1.3,
    )

    add_notes(
        s11,
        "講者 B（范欣倚）",
        "45 秒",
        """這頁是我們回顧的三篇代表性文獻，也對應到植物辨識的三個技術階段。
2014 年的 Pl@ntNet 教會我們顯示多個候選物種給使用者比對，同時要留意歐美資料集的地理偏誤，所以我們專抓台灣區資料。
2016 年經典的 PlantVillage CNN 在實驗室白底拿到 99%，但搬到戶外背景準確率會掉很多，因此我們兩套模型一開始就都用真實戶外背景訓練。
2025 年 ICCV 的 AgroBench 評測了最新的多模態大型語言模型，發現它們雖然很會說話，但在細粒度物種容易猜錯又有幻覺風險。這也是我們最後決定用「專精小模型加上人工核對知識庫」純離線運作的原因。""",
        script_log,
        11,
        "文獻回顧與系統定位",
    )

    # =========================================================================
    # SLIDE 12: Live Demo Plan, Limitations & Future Work
    # =========================================================================
    s12 = prs.slides.add_slide(blank)
    add_header_footer(s12, "11 / 實機展示與未來展望", "現場 Demo 流程、系統限制與後續改進", 12, "開源程式碼與完整模型已上架 GitHub，支援任何電腦一鍵重現")

    # Left column: Live Demo checklist
    add_rect(s12, Inches(0.75), Inches(1.88), Inches(5.65), Inches(4.78), fill_color=WHITE, line_color=PINE, line_pt=1.2)
    add_rect(s12, Inches(0.75), Inches(1.88), Inches(5.65), Inches(0.52), fill_color=PINE)
    add_text(s12, Inches(0.95), Inches(1.98), Inches(5.2), Inches(0.35), "現場實機 Demo（預計 2 分鐘）", size=15, bold=True, color=WHITE)
    add_bullets(
        s12,
        Inches(0.95),
        Inches(2.58),
        Inches(5.25),
        Inches(3.9),
        [
            ("測試 1：手機實拍原圖（隱私驗證）", "展示系統自動偵測並移除照片內嵌 GPS 座標與 EXIF 資訊。"),
            ("測試 2：姑婆芋／芋頭（安全防禦）", "展示 Top-3 信心進度條、紅色高風險警示框、滴水分辨按鈕與葉片健康 CNN 結果。"),
            ("測試 3：評估與授權透明頁（Tab 3）", "展示 v1 → v2 迭代對照表、混淆矩陣與 1,600 筆 CC 授權稽核清冊。"),
        ],
        title_size=14,
        body_size=13,
        space_after=16,
    )

    # Right column: Honest limitations & future work
    add_rect(s12, Inches(6.72), Inches(1.88), Inches(5.86), Inches(3.45), fill_color=STONE_BG, line_color=LINE_SUBTLE)
    add_text(s12, Inches(6.95), Inches(2.02), Inches(5.4), Inches(0.36), "目前限制與後續可擴充方向", size=15, bold=True, color=INK_DARK)
    add_bullets(
        s12,
        Inches(6.95),
        Inches(2.48),
        Inches(5.4),
        Inches(2.75),
        [
            ("收錄物種數有限（OOD 限制）", "目前涵蓋 8 種台灣植物，未來可持續擴充至 30–50 種校園與登山常見植物。"),
            ("資料前處理強化", "加入自動過濾「佔位圖」與遠景偵測，並在介面提示補拍近距離葉脈或花朵。"),
            ("葉片健康跨物種驗證", "目前健康模型以豆類戶外葉片訓練，未來可蒐集台灣原生植物實拍病葉進行微調。"),
        ],
        title_size=13.5,
        body_size=12.5,
        space_after=11,
    )

    # Bottom right GitHub card
    add_rect(s12, Inches(6.72), Inches(5.52), Inches(5.86), Inches(1.14), fill_color=PINE_SOFT, line_color=PINE)
    add_text(s12, Inches(6.95), Inches(5.64), Inches(5.4), Inches(0.32), "專案開源位置（含模型權重與一鍵啟動腳本）", size=12.5, bold=True, color=PINE)
    add_text(s12, Inches(6.95), Inches(6.00), Inches(5.4), Inches(0.45), "https://github.com/turkceqian-hub/AI-Ethics\n謝謝老師與各位同學，接下來進入實機 Demo。", size=13, bold=True, color=INK_DARK, line_spacing=1.35)

    add_notes(
        s12,
        "講者 B（范欣倚）",
        "35 秒",
        """最後簡短總結目前的限制跟未來方向。目前我們收錄了 8 種植物，而且從錯誤分析裡學到未來還要加上佔位圖過濾，並針對台灣植物補拍更多病葉樣本。
我們已經把整份程式碼、訓練好的模型跟 Windows 一鍵啟動腳本都推上 GitHub 了，在別台電腦下載後點兩下就能離線執行。
我們的簡報到這邊結束，接下來直接切換畫面，實際 Demo 系統給老師跟大家看！""",
        script_log,
        12,
        "實機展示與未來展望",
    )

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    prs.save(str(PPTX_OUT))
    print(f"Saved PowerPoint: {PPTX_OUT} ({len(prs.slides)} slides)")

    # Write clean standalone speaker script Markdown
    md_lines = [
        "# 《AI 辨識台灣的植物》期末簡報口頭講稿（兩人分工版）",
        "",
        "- **總報告時間**：約 8 分鐘口頭報告 ＋ 2 分鐘實機 Demo（合計約 10 分鐘）",
        "- **建議分工**：P01–P05 趙欣儀（約 3.5 分鐘）｜ P06–P12 范欣倚（約 4.5 分鐘＋實機 Demo）",
        "- **備註**：每頁講稿皆已同步寫入 `.pptx` 檔案的「備忘稿（Speaker Notes）」，上台時 PowerPoint 開啟簡報者檢視即可直接看提示。",
        "",
        "---",
        "",
    ]
    for item in script_log:
        md_lines.extend(
            [
                f"## Slide {item['page']:02d}｜{item['title']}",
                f"**負責講者**：{item['speaker']}　｜　**建議時間**：{item['duration']}",
                "",
                item["text"],
                "",
                "---",
                "",
            ]
        )

    md_lines.extend(
        [
            "## 實機 Demo 口白提示（接在 Slide 12 之後，約 2 分鐘）",
            "",
            "1. **切到瀏覽器 `http://localhost:8501`**（事先開好 Tab 1）：",
            "   > 「我們現在把一張手機實拍的照片傳進去。大家可以看到照片底下馬上跳出綠框，顯示系統已經在記憶體裡清除了 GPS 座標跟 EXIF 資訊，而且整個辨識完全沒有連外網。」",
            "2. **上傳姑婆芋（或芋頭）測試照**：",
            "   > 「接下來我們測一張姑婆芋。除了 Top-3 信心條跟底下葉片健康初檢之外，系統偵測到高風險有毒物種直接跳出紅色警告；點這個按鈕就能立刻看到滴水測試跟葉柄位置的三招分辨法。」",
            "3. **切到 Tab 3（模型評估與資料授權透明頁）**：",
            "   > 「最後這個分頁我們把 v1 跟 v2 的對照表、8×8 混淆矩陣、錯誤圖鑑，還有底下 1,600 筆 iNaturalist 開放授權紀錄都透明公開在系統裡。以上是我們的 Demo，謝謝大家，歡迎老師提問！」",
            "",
        ]
    )
    SCRIPT_OUT.write_text("\n".join(md_lines), encoding="utf-8")
    print(f"Saved Speaker Script: {SCRIPT_OUT}")


if __name__ == "__main__":
    build_deck()
