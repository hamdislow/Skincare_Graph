"""Bangun PDF cheatsheet Git untuk project skincare-graph.

Jalankan dari root project:
    python3 scripts/build_cheatsheet_pdf.py

Output: docs/GIT-Cheatsheet.pdf
"""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    XPreformatted,
)

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "GIT-Cheatsheet.pdf"

# ---------------------------------------------------------------- font
SANS = "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf"
SANS_BOLD = "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf"
SANS_OBL = "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Oblique.ttf"
MONO = "/usr/share/fonts/liberation-mono-fonts/LiberationMono-Regular.ttf"
MONO_BOLD = "/usr/share/fonts/liberation-mono-fonts/LiberationMono-Bold.ttf"

pdfmetrics.registerFont(TTFont("Sans", SANS))
pdfmetrics.registerFont(TTFont("Sans-Bold", SANS_BOLD))
pdfmetrics.registerFont(TTFont("Sans-Oblique", SANS_OBL))
pdfmetrics.registerFont(TTFont("Mono", MONO))
pdfmetrics.registerFont(TTFont("Mono-Bold", MONO_BOLD))
pdfmetrics.registerFontFamily(
    "Sans", normal="Sans", bold="Sans-Bold", italic="Sans-Oblique", boldItalic="Sans-Bold"
)

# ---------------------------------------------------------------- palette
INK = colors.HexColor("#1B2430")
MUTED = colors.HexColor("#5B6775")
PRIMARY = colors.HexColor("#114B7A")
PRIMARY_SOFT = colors.HexColor("#E8F0F7")
RULE = colors.HexColor("#D8DEE6")
CODE_BG = colors.HexColor("#F4F6F9")
GREEN = colors.HexColor("#14665B")
AMBER_BG = colors.HexColor("#FDF3E7")
AMBER = colors.HexColor("#B45309")
RED_BG = colors.HexColor("#FDECEC")
RED = colors.HexColor("#B42318")

# ---------------------------------------------------------------- styles
BODY = ParagraphStyle(
    "Body",
    fontName="Sans",
    fontSize=8.8,
    leading=12.6,
    textColor=INK,
    alignment=TA_LEFT,
    spaceAfter=0,
)
SMALL = ParagraphStyle("Small", parent=BODY, fontSize=7.8, leading=11, textColor=MUTED)
H2 = ParagraphStyle(
    "H2",
    fontName="Sans-Bold",
    fontSize=9.6,
    leading=12,
    textColor=PRIMARY,
    spaceBefore=9,
    spaceAfter=4,
)
CODE = ParagraphStyle(
    "Code",
    fontName="Mono",
    fontSize=8.1,
    leading=11.6,
    textColor=INK,
    backColor=CODE_BG,
    borderColor=RULE,
    borderWidth=0.6,
    borderPadding=(6, 7, 6, 7),
    borderRadius=3,
    leftIndent=0,
    rightIndent=0,
)
CODE_BIG = ParagraphStyle("CodeBig", parent=CODE, fontSize=11.2, leading=18.5)


def esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def code(text: str, style: ParagraphStyle = CODE) -> XPreformatted:
    return XPreformatted(esc(text).rstrip("\n"), style)


def callout(text: str, bg, bar, color=INK) -> Table:
    para = Paragraph(text, ParagraphStyle("callout", parent=BODY, textColor=color, fontSize=8.4, leading=12))
    table = Table([[para]], colWidths=[None])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), bg),
                ("LINEBEFORE", (0, 0), (0, -1), 2.6, bar),
                ("BOX", (0, 0), (-1, -1), 0, bg),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return table


def kv_table(rows: list[tuple[str, str]], col1: float = 58 * mm) -> Table:
    data = [
        [Paragraph(f'<font name="Mono">{esc(k)}</font>', BODY), Paragraph(v, BODY)]
        for k, v in rows
    ]
    table = Table(data, colWidths=[col1, None])
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEBELOW", (0, 0), (-1, -2), 0.4, RULE),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (0, -1), 8),
            ]
        )
    )
    return table


def flow_strip() -> Table:
    box_style = ParagraphStyle(
        "box",
        fontName="Sans-Bold",
        fontSize=8.2,
        leading=10.4,
        textColor=colors.white,
        alignment=1,
    )
    steps = ["1<br/>Branch", "2<br/>Commit", "3<br/>Push", "4<br/>Pull request"]
    arrow = Paragraph(
        '<font name="Sans-Bold" size="12" color="#5B6775">&rarr;</font>',
        ParagraphStyle("arrow", alignment=1, leading=14),
    )
    cells = []
    widths = []
    for i, step in enumerate(steps):
        cells.append(Paragraph(step, box_style))
        widths.append(33 * mm)
        if i < len(steps) - 1:
            cells.append(arrow)
            widths.append(9 * mm)
    table = Table([cells], colWidths=widths)
    style = [
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]
    for i in range(0, len(cells), 2):
        style.extend(
            [
                ("BACKGROUND", (i, 0), (i, 0), PRIMARY),
                ("TOPPADDING", (i, 0), (i, 0), 7),
                ("BOTTOMPADDING", (i, 0), (i, 0), 7),
            ]
        )
    table.setStyle(TableStyle(style))
    return table


def header_block() -> Table:
    title = Paragraph(
        '<font name="Sans-Bold" size="19" color="white">Git Cheatsheet Harian</font>',
        ParagraphStyle("t", leading=22),
    )
    sub = Paragraph(
        '<font name="Sans" size="8.6" color="#C9DCEB">'
        "Proyek skincare-graph &middot; kerja kelompok 3 orang &middot; repo publik GitHub"
        "</font>",
        ParagraphStyle("s", leading=13),
    )
    inner = Table([[title], [sub]], colWidths=[None])
    inner.setStyle(
        TableStyle(
            [
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ]
        )
    )
    outer = Table([[inner]], colWidths=[None])
    outer.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PRIMARY),
                ("LEFTPADDING", (0, 0), (-1, -1), 14),
                ("RIGHTPADDING", (0, 0), (-1, -1), 14),
                ("TOPPADDING", (0, 0), (-1, -1), 12),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
            ]
        )
    )
    return outer


def build_story() -> list:
    story: list = [header_block(), Spacer(1, 3 * mm)]

    # ---- 1. alur harian -------------------------------------------------
    story.append(Paragraph("1 &nbsp; Alur Harian &mdash; 6 perintah ini saja", H2))
    story.append(
        code(
            "git pull                          # 1. ambil update terbaru\n"
            "git switch -c feat/tugas-ku       # 2. bikin branch sendiri\n"
            "# ...kerja...\n"
            "git add -A                        # 3. tandai perubahan\n"
            'git commit -m "feat: ..."         # 4. simpan\n'
            "git push -u origin feat/tugas-ku  # 5. kirim ke GitHub"
        )
    )
    story.append(Spacer(1, 2.5 * mm))
    story.append(
        Paragraph(
            'Di GitHub: <b>Compare &amp; pull request</b> &rarr; <b>Create pull request</b> '
            '&rarr; <b>Merge</b>. Lalu kembali ke main:',
            BODY,
        )
    )
    story.append(Spacer(1, 1.6 * mm))
    story.append(code("git switch main && git pull"))

    # ---- 2. perintah tambahan ------------------------------------------
    story.append(Paragraph("2 &nbsp; Kalau Butuh", H2))
    story.append(
        kv_table(
            [
                ("git status", "Lagi ada perubahan apa?"),
                ("git diff", "Isi perubahannya apa?"),
                ("git restore nama_file", "Batalkan edit satu file"),
                ("git stash", "Simpan pekerjaan sementara"),
                ("git stash pop", "Ambil lagi pekerjaan yang disimpan"),
                ("git lg", "Lihat riwayat commit (kalau alias dipasang)"),
            ]
        )
    )

    # ---- 3. pesan commit -----------------------------------------------
    story.append(Paragraph("3 &nbsp; Format Pesan Commit", H2))
    story.append(
        kv_table(
            [
                ("feat:", "Fitur baru"),
                ("fix:", "Perbaiki bug"),
                ("docs:", "Dokumentasi"),
                ("chore:", "Rutinitas / konfigurasi"),
            ],
            col1=20 * mm,
        )
    )
    story.append(Spacer(1, 1.8 * mm))
    story.append(code('git commit -m "feat: import interactions.csv ke Neo4j"'))

    # ---- 4. aturan ------------------------------------------------------
    story.append(Paragraph("4 &nbsp; Empat Aturan", H2))
    rules = [
        ("Jangan commit ke main.", "Selalu lewat branch + pull request."),
        ("Jangan commit .env atau dataset.", "Cek dulu dengan <font name=\"Mono\">git status</font>."),
        ("git pull sebelum mulai kerja.", "Supaya tidak bentrok dengan anggota lain."),
        ("Satu tugas = satu branch.", "Selesai &amp; merge, hapus branch-nya."),
    ]
    rows = [
        [
            Paragraph(
                f'<font name="Sans-Bold" size="13" color="#114B7A">{i}</font>',
                ParagraphStyle("n", leading=15),
            ),
            Paragraph(f"<b>{title}</b> {desc}", BODY),
        ]
        for i, (title, desc) in enumerate(rules, start=1)
    ]
    rule_table = Table(rows, colWidths=[8 * mm, None])
    rule_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(rule_table)

    # ---- 5. konflik -----------------------------------------------------
    story.append(Paragraph("5 &nbsp; Kalau Ada Konflik", H2))
    story.append(
        code(
            "git status                    # lihat file yang konflik\n"
            "# buka file, hapus tanda <<<<<<< ======= >>>>>>>\n"
            "git add nama_file\n"
            'git commit -m "fix: selesaikan konflik"'
        )
    )
    story.append(Spacer(1, 1.8 * mm))
    story.append(
        Paragraph(
            'Bingung? Batalkan dulu: <font name="Mono">git merge --abort</font> '
            "lalu ulangi dengan tenang.",
            SMALL,
        )
    )

    # ---- 6. warning -----------------------------------------------------
    story.append(Spacer(1, 3.5 * mm))
    story.append(
        callout(
            '<b>Jangan pernah masuk commit:</b> <font name="Mono">.env</font> '
            "(password/token), dataset <font name=\"Mono\">data/raw/</font>, "
            "file lebih dari 5 MB. Repo ini publik &mdash; semua yang ter-commit "
            "bisa dilihat siapa saja, selamanya.",
            RED_BG,
            RED,
            RED,
        )
    )

    story.append(Spacer(1, 2.5 * mm))
    story.append(
        Paragraph(
            'Halaman berikutnya: <b>kartu meja</b> &mdash; cetak dan tempel di dekat meja.',
            ParagraphStyle("nextpage", parent=SMALL, alignment=2),
        )
    )

    # ---------------------------------------------------------------- page 2
    story.append(PageBreak())
    story.append(
        Paragraph(
            '<font name="Sans-Bold" size="17" color="#114B7A">Kartu Meja</font>',
            ParagraphStyle("card", leading=21, spaceAfter=2),
        )
    )
    story.append(
        Paragraph(
            "Cetak halaman ini dan tempel di dekat meja. Kalau lupa alurnya, buka halaman ini.",
            SMALL,
        )
    )
    story.append(Spacer(1, 4 * mm))
    story.append(flow_strip())
    story.append(Spacer(1, 6 * mm))
    story.append(
        code(
            "git pull\n"
            "git switch -c feat/xxx\n"
            "git status\n"
            "git add -A\n"
            'git commit -m "feat: xxx"\n'
            "git push -u origin feat/xxx\n"
            "# --> Pull Request di GitHub --> Merge\n"
            "git switch main && git pull",
            CODE_BIG,
        )
    )
    story.append(Spacer(1, 6 * mm))
    big_rules = [
        ("Pull dulu", "sebelum menyentuh file apa pun."),
        ("Branch sendiri", "jangan pernah kerja langsung di main."),
        ("PR sebelum merge", "minta 1 anggota mereview."),
        ("Tanpa .env &amp; dataset", "repo ini publik, jangan bocorkan rahasia."),
    ]
    big_rows = [
        [
            Paragraph(
                f'<font name="Sans-Bold" size="20" color="#114B7A">{i}</font>',
                ParagraphStyle("bn", leading=24),
            ),
            Paragraph(
                f'<font name="Sans-Bold" size="11">{t}</font><br/>'
                f'<font name="Sans" size="9" color="#5B6775">{d}</font>',
                ParagraphStyle("bd", leading=15),
            ),
        ]
        for i, (t, d) in enumerate(big_rules, start=1)
    ]
    big = Table(big_rows, colWidths=[11 * mm, None])
    big.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LINEBELOW", (0, 0), (-1, -2), 0.4, RULE),
            ]
        )
    )
    story.append(big)
    story.append(Spacer(1, 7 * mm))
    story.append(
        Paragraph(
            '<font name="Sans-Bold" size="11" color="#114B7A">Kalau Salah Langkah</font>',
            ParagraphStyle("rescue", leading=15, spaceAfter=3),
        )
    )
    story.append(
        kv_table(
            [
                ("git restore --staged file", "Batalkan <i>git add</i>, file tetap diedit"),
                ("git restore file", "Buang semua editan pada satu file"),
                ("git reset --soft HEAD~1", "Batalkan commit terakhir, perubahan tetap ada"),
                ("git revert <sha>", "Batalkan commit yang sudah terlanjur di-push"),
                ("git stash  /  git stash pop", "Simpan pekerjaan sementara, lalu ambil lagi"),
                ("git log origin/main..HEAD", "Lihat commit yang belum dikirim"),
            ],
            col1=62 * mm,
        )
    )
    story.append(Spacer(1, 7 * mm))
    story.append(
        Paragraph(
            '<font name="Sans-Bold" size="11" color="#114B7A">Sebelum Menutup Laptop</font>',
            ParagraphStyle("checklist", leading=15, spaceBefore=0, spaceAfter=2),
        )
    )
    checks = [
        "Sudah <font name=\"Mono\">commit</font> dan <font name=\"Mono\">push</font>?",
        "Sudah buka pull request (kalau tugasnya selesai)?",
        "<font name=\"Mono\">git status</font> bersih, tidak ada file nyasar?",
    ]
    check_rows = [
        [
            Paragraph('<font name="Mono" color="#114B7A">[ ]</font>', BODY),
            Paragraph(item, BODY),
        ]
        for item in checks
    ]
    check_table = Table(check_rows, colWidths=[8 * mm, None])
    check_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 1.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(check_table)
    story.append(Spacer(1, 7 * mm))
    story.append(
        callout(
            "Butuh versi panjang (rebase, cherry-pick, pemulihan darurat)? "
            "Baca <font name=\"Mono\">docs/GIT_CHEATSHEET.md</font> di repo.",
            PRIMARY_SOFT,
            PRIMARY,
        )
    )
    return story


def footer(canvas: Canvas, doc: BaseDocTemplate) -> None:
    canvas.saveState()
    width, _ = A4
    canvas.setStrokeColor(RULE)
    canvas.setLineWidth(0.5)
    canvas.line(16 * mm, 13.5 * mm, width - 16 * mm, 13.5 * mm)
    canvas.setFont("Sans", 7.2)
    canvas.setFillColor(MUTED)
    canvas.drawString(16 * mm, 9.8 * mm, "Git Cheatsheet · skincare-graph")
    canvas.drawRightString(width - 16 * mm, 9.8 * mm, f"Halaman {doc.page}")
    canvas.restoreState()


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc = BaseDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=13 * mm,
        bottomMargin=16 * mm,
        title="Git Cheatsheet Harian — skincare-graph",
        author="Kelompok Proyek Graf",
        subject="Panduan penggunaan Git sehari-hari untuk kerja kelompok",
        creator="scripts/build_cheatsheet_pdf.py",
    )
    frame = Frame(
        doc.leftMargin,
        doc.bottomMargin,
        doc.width,
        doc.height,
        id="main",
        leftPadding=0,
        rightPadding=0,
        topPadding=0,
        bottomPadding=0,
    )
    doc.addPageTemplates([PageTemplate(id="page", frames=[frame], onPage=footer)])
    doc.build(build_story())
    print(f"OK -> {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
