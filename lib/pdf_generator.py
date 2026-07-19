"""reportlabによる請求書PDF生成。

reportlab同梱のCIDフォント(HeiseiMin-W3等)は実体グリフを持たずビューア側のCJKフォントに
依存するため、環境によっては文字化け・空白表示になる（PDFビューアがCJKフォントを
持たない場合）。そのためWindows標準搭載の日本語TrueTypeフォント(メイリオ)を実際に
埋め込む方式を採用し、どの環境で開いても表示を保証する。
"""
import re
from pathlib import Path

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_CENTER
from reportlab.platypus import (
    SimpleDocTemplate,
    Table,
    TableStyle,
    Paragraph,
    Spacer,
)

FONT_REGULAR = "NotoJP-Regular"
FONT_BOLD = "NotoJP-Bold"

# (フォント名, ファイルパス, TTCの場合のsubfontIndex) の優先順に試す
_FONT_CANDIDATES = [
    (FONT_REGULAR, "C:/Windows/Fonts/meiryo.ttc", 0, FONT_BOLD, "C:/Windows/Fonts/meiryob.ttc", 0),
    (FONT_REGULAR, "C:/Windows/Fonts/YuGothR.ttc", 0, FONT_BOLD, "C:/Windows/Fonts/YuGothB.ttc", 0),
    (FONT_REGULAR, "C:/Windows/Fonts/msgothic.ttc", 0, FONT_BOLD, "C:/Windows/Fonts/msgothic.ttc", 0),
]

_fonts_registered = False


def _register_fonts():
    global _fonts_registered
    if _fonts_registered:
        return

    for reg_name, reg_path, reg_idx, bold_name, bold_path, bold_idx in _FONT_CANDIDATES:
        if Path(reg_path).exists() and Path(bold_path).exists():
            pdfmetrics.registerFont(TTFont(reg_name, reg_path, subfontIndex=reg_idx))
            pdfmetrics.registerFont(TTFont(bold_name, bold_path, subfontIndex=bold_idx))
            _fonts_registered = True
            return

    # Windows標準フォントが見つからない場合のフォールバック
    # （ビューア側にCJKフォントが無いと文字が表示されない可能性がある）
    pdfmetrics.registerFont(UnicodeCIDFont("HeiseiMin-W3"))
    pdfmetrics.registerFont(UnicodeCIDFont("HeiseiKakuGo-W5"))
    globals()["FONT_REGULAR"] = "HeiseiMin-W3"
    globals()["FONT_BOLD"] = "HeiseiKakuGo-W5"
    _fonts_registered = True


def yen(value) -> str:
    return f"¥{int(round(value)):,}"


def sanitize_filename(name: str) -> str:
    name = re.sub(r'[\\/:*?"<>|]', "_", name or "")
    return name.strip() or "invoice"


def _style(name, font=None, size=9, alignment=TA_LEFT, leading=None, color=colors.black):
    return ParagraphStyle(
        name,
        fontName=font or FONT_REGULAR,
        fontSize=size,
        leading=leading or size * 1.5,
        alignment=alignment,
        textColor=color,
        wordWrap="CJK",
    )


def generate_invoice_pdf(invoice, company, output_dir: Path) -> Path:
    """invoice(lib.models.Invoice), company(lib.models.CompanyProfile) からPDFを生成し保存パスを返す。"""
    _register_fonts()

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{sanitize_filename(invoice.invoice_no)}_{sanitize_filename(invoice.client_name)}.pdf"
    output_path = output_dir / filename

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
    )

    title_style = _style("title", font=FONT_BOLD, size=20, alignment=TA_CENTER)
    normal = _style("normal")
    normal_bold = _style("normal_bold", font=FONT_BOLD)
    right = _style("right", alignment=TA_RIGHT)
    small = _style("small", size=8)

    elements = []
    elements.append(Paragraph("請求書", title_style))
    elements.append(Spacer(1, 8 * mm))

    header_left = [
        Paragraph(f"{invoice.client_name} 様", _style("client", font=FONT_BOLD, size=13)),
    ]
    if invoice.client_address:
        header_left.append(Paragraph(invoice.client_address, normal))
    header_left.append(Spacer(1, 4 * mm))
    header_left.append(Paragraph(f"件名：{invoice.subject or ''}", normal))

    company_lines = [company.name]
    if company.registration_number:
        company_lines.append(f"登録番号：{company.registration_number}")
    if company.address:
        company_lines.append(company.address)
    if company.phone:
        company_lines.append(f"TEL：{company.phone}")
    if company.email:
        company_lines.append(company.email)

    header_right = [
        Paragraph(f"請求書番号：{invoice.invoice_no}", right),
        Paragraph(f"発行日：{invoice.issue_date}", right),
        Paragraph(f"支払期限：{invoice.due_date or ''}", right),
        Spacer(1, 4 * mm),
    ] + [Paragraph(line, right) for line in company_lines if line]

    header_table = Table(
        [[header_left, header_right]],
        colWidths=[95 * mm, 75 * mm],
    )
    header_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    elements.append(header_table)
    elements.append(Spacer(1, 6 * mm))

    total_box = Table(
        [[Paragraph("ご請求金額（税込）", normal_bold), Paragraph(yen(invoice.total_amount), _style("total", font=FONT_BOLD, size=16, alignment=TA_RIGHT))]],
        colWidths=[95 * mm, 75 * mm],
    )
    total_box.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 1, colors.black),
                ("BACKGROUND", (0, 0), (-1, -1), colors.Color(0.93, 0.93, 0.93)),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    elements.append(total_box)
    elements.append(Spacer(1, 8 * mm))

    table_header = ["品目", "数量", "単価", "税区分", "金額"]
    item_rows = [table_header]
    for item in invoice.items:
        item_rows.append(
            [
                Paragraph(str(item["item_name"]), normal),
                Paragraph(f"{item['quantity']:g}", right),
                Paragraph(yen(item["unit_price"]), right),
                Paragraph(str(item["tax_type"]), _style("tax_type", alignment=TA_CENTER)),
                Paragraph(yen(item["amount"]), right),
            ]
        )

    items_table = Table(
        item_rows,
        colWidths=[70 * mm, 20 * mm, 30 * mm, 20 * mm, 30 * mm],
        repeatRows=1,
    )
    items_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.Color(0.85, 0.85, 0.85)),
                ("FONTNAME", (0, 0), (-1, 0), FONT_BOLD),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(items_table)
    elements.append(Spacer(1, 4 * mm))

    summary_rows = [
        ["小計", yen(invoice.subtotal)],
        ["消費税", yen(invoice.tax_amount)],
        ["合計", yen(invoice.total_amount)],
    ]
    summary_table = Table(
        [[Paragraph(a, right), Paragraph(b, right)] for a, b in summary_rows],
        colWidths=[140 * mm, 30 * mm],
    )
    summary_table.setStyle(
        TableStyle(
            [
                ("LINEABOVE", (0, -1), (-1, -1), 1, colors.black),
                ("FONTNAME", (0, -1), (-1, -1), FONT_BOLD),
            ]
        )
    )
    elements.append(summary_table)
    elements.append(Spacer(1, 8 * mm))

    if invoice.note:
        elements.append(Paragraph("備考", normal_bold))
        elements.append(Paragraph(invoice.note, normal))
        elements.append(Spacer(1, 6 * mm))

    if company.bank_name:
        elements.append(Paragraph("お振込先", normal_bold))
        bank_line = (
            f"{company.bank_name} {company.bank_branch} "
            f"{company.bank_account_type} {company.bank_account_number} "
            f"{company.bank_account_holder}"
        )
        elements.append(Paragraph(bank_line, normal))

    doc.build(elements)
    return output_path
