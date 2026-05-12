import os
import pandas as pd
from groq import Groq
from dotenv import load_dotenv
from datetime import date
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

# ── CONFIG ───────────────────────────────────────────────
CLIENT_NAME = "John Doe"          # 👈 Change this before sending
CSV_FILE    = "scanner_data.csv"  # 👈 Change to your CSV filename
BRAND_NAME  = "Eze Chidiebere Favour"
BRAND_EMAIL = "ezechidiebere16@gmail.com"
BRAND_FIVERR = "fiverr.com/s/AybGV6R"
TAGLINE     = "Data cleaned. Insights delivered."

NAVY  = colors.HexColor("#1B2A4A")
TEAL  = colors.HexColor("#00A8A8")
WHITE = colors.white
LIGHT_GRAY = colors.HexColor("#F4F6F9")

load_dotenv()
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

# ── 1. LOAD & CLEAN ──────────────────────────────────────
df = pd.read_csv(CSV_FILE)
df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")
df.dropna(how="all", inplace=True)
df.drop_duplicates(inplace=True)

# Drop unnamed index column if present
if "unnamed:_0" in df.columns:
    df.drop(columns=["unnamed:_0"], inplace=True)

print(f"✅ Loaded: {df.shape[0]} rows, {df.shape[1]} columns")

cleaned_filename = f"Cleaned_{CSV_FILE}"
df.to_csv(cleaned_filename, index=False)
print(f"✅ Cleaned file saved as: {cleaned_filename}")

# ── 2. BUILD SUMMARY FOR AI ──────────────────────────────
summary = f"""
Dataset shape: {df.shape[0]} rows, {df.shape[1]} columns
Columns: {list(df.columns)}
Sample (first 3 rows):
{df.head(3).to_string()}
Missing values per column:
{df.isnull().sum().to_string()}
"""

# ── 3. SEND TO GROQ ──────────────────────────────────────
print("🤖 Calling Groq AI...")
chat = client.chat.completions.create(
    model="llama-3.3-70b-versatile",
    messages=[
        {
            "role": "system",
            "content": (
                "You are a professional data analyst assistant. "
                "Analyze dataset summaries and return exactly this structure:\n\n"
                "INSIGHT 1: [title] | [explanation]\n"
                "INSIGHT 2: [title] | [explanation]\n"
                "INSIGHT 3: [title] | [explanation]\n"
                "CONCERN 1: [title] | [explanation]\n"
                "CONCERN 2: [title] | [explanation]\n"
                "RECOMMENDATION: [one clear next step for the client]\n\n"
                "Keep each explanation to 1-2 sentences. Be specific and professional."
            )
        },
        {
            "role": "user",
            "content": f"Analyze this dataset summary:\n{summary}"
        }
    ]
)

ai_text = chat.choices[0].message.content
print("✅ AI analysis received.")

# ── 4. PARSE AI RESPONSE ─────────────────────────────────
def parse_ai(text):
    insights, concerns, recommendation = [], [], ""
    for line in text.strip().split("\n"):
        line = line.strip()
        if line.startswith("INSIGHT") and "|" in line:
            parts = line.split("|", 1)
            title = parts[0].split(":", 1)[-1].strip()
            body  = parts[1].strip()
            insights.append((title, body))
        elif line.startswith("CONCERN") and "|" in line:
            parts = line.split("|", 1)
            title = parts[0].split(":", 1)[-1].strip()
            body  = parts[1].strip()
            concerns.append((title, body))
        elif line.startswith("RECOMMENDATION"):
            raw = line.split(":", 1)[-1].strip()
            recommendation = raw.split("|")[-1].strip() if "|" in raw else raw
    return insights, concerns, recommendation

insights, concerns, recommendation = parse_ai(ai_text)

# ── 5. BUILD PDF ─────────────────────────────────────────
output_filename = f"Data_Report_{CLIENT_NAME.replace(' ', '_')}_{date.today()}.pdf"

doc = SimpleDocTemplate(
    output_filename,
    pagesize=letter,
    rightMargin=0.75*inch,
    leftMargin=0.75*inch,
    topMargin=0.75*inch,
    bottomMargin=0.75*inch
)

styles = getSampleStyleSheet()

# Custom styles
style_cover_name = ParagraphStyle("CoverName", fontSize=28, textColor=WHITE,
    alignment=TA_CENTER, fontName="Helvetica-Bold", spaceAfter=6)
style_cover_sub = ParagraphStyle("CoverSub", fontSize=13, textColor=TEAL,
    alignment=TA_CENTER, fontName="Helvetica", spaceAfter=4)
style_cover_client = ParagraphStyle("CoverClient", fontSize=16, textColor=WHITE,
    alignment=TA_CENTER, fontName="Helvetica", spaceAfter=4)
style_section_title = ParagraphStyle("SectionTitle", fontSize=14, textColor=NAVY,
    fontName="Helvetica-Bold", spaceAfter=8, spaceBefore=16)
style_insight_title = ParagraphStyle("InsightTitle", fontSize=11, textColor=TEAL,
    fontName="Helvetica-Bold", spaceAfter=2)
style_body = ParagraphStyle("Body", fontSize=10, textColor=colors.HexColor("#333333"),
    fontName="Helvetica", spaceAfter=6, leading=15)
style_footer = ParagraphStyle("Footer", fontSize=8, textColor=colors.gray,
    alignment=TA_CENTER, fontName="Helvetica")
style_tag = ParagraphStyle("Tag", fontSize=9, textColor=WHITE,
    fontName="Helvetica-Bold", alignment=TA_CENTER)

story = []

# ── COVER PAGE ───────────────────────────────────────────
# Navy header block (simulated with a colored table)
cover_data = [[Paragraph(BRAND_NAME, style_cover_name)],
              [Paragraph("DATA ANALYSIS REPORT", style_cover_sub)],
              [Spacer(1, 0.1*inch)],
              [Paragraph(f"Prepared for: {CLIENT_NAME}", style_cover_client)],
              [Paragraph(f"Date: {date.today().strftime('%B %d, %Y')}", style_cover_sub)]]

cover_table = Table(cover_data, colWidths=[7*inch])
cover_table.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, -1), NAVY),
    ("TOPPADDING",    (0, 0), (-1, -1), 40),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 40),
    ("LEFTPADDING",   (0, 0), (-1, -1), 30),
    ("RIGHTPADDING",  (0, 0), (-1, -1), 30),
    ("ROUNDEDCORNERS", [8]),
]))
story.append(cover_table)
story.append(Spacer(1, 0.3*inch))

# Tagline teal strip
tagline_table = Table([[Paragraph(f'"{TAGLINE}"', style_tag)]], colWidths=[7*inch])
tagline_table.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, -1), TEAL),
    ("TOPPADDING",    (0, 0), (-1, -1), 10),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
]))
story.append(tagline_table)
story.append(Spacer(1, 0.3*inch))

# Welcome note
story.append(Paragraph(f"Dear {CLIENT_NAME.split()[0]},", style_body))
story.append(Paragraph(
    "Thank you for trusting me with your data. This report presents a full analysis of your dataset, "
    "including key insights, data quality observations, and actionable recommendations. "
    "My goal is not just to clean your data — but to help you understand it and make better decisions with it. "
    "You're not just a client; you're a valued partner.",
    style_body
))
story.append(Spacer(1, 0.2*inch))
story.append(HRFlowable(width="100%", thickness=1, color=TEAL))
story.append(PageBreak())

# ── SECTION 1: DATASET OVERVIEW ──────────────────────────
story.append(Paragraph("01 — Dataset Overview", style_section_title))
story.append(HRFlowable(width="100%", thickness=1, color=TEAL))
story.append(Spacer(1, 0.1*inch))

overview_data = [
    ["Metric", "Value"],
    ["Total Rows", f"{df.shape[0]:,}"],
    ["Total Columns", str(df.shape[1])],
    ["Duplicates Removed", "Yes"],
    ["Empty Rows Removed", "Yes"],
    ["Missing Values", str(df.isnull().sum().sum())],
    ["Report Date", str(date.today().strftime("%B %d, %Y"))],
]
overview_table = Table(overview_data, colWidths=[3.5*inch, 3.5*inch])
overview_table.setStyle(TableStyle([
    ("BACKGROUND",   (0, 0), (-1, 0), NAVY),
    ("TEXTCOLOR",    (0, 0), (-1, 0), WHITE),
    ("FONTNAME",     (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTSIZE",     (0, 0), (-1, -1), 10),
    ("BACKGROUND",   (0, 1), (-1, -1), LIGHT_GRAY),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, LIGHT_GRAY]),
    ("GRID",         (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
    ("TOPPADDING",   (0, 0), (-1, -1), 8),
    ("BOTTOMPADDING",(0, 0), (-1, -1), 8),
    ("LEFTPADDING",  (0, 0), (-1, -1), 12),
]))
story.append(overview_table)
story.append(Spacer(1, 0.2*inch))

# Column types table
story.append(Paragraph("Column Data Types", style_insight_title))
col_data = [["Column Name", "Data Type"]]
for col, dtype in df.dtypes.items():
    col_data.append([col, str(dtype)])
col_table = Table(col_data, colWidths=[3.5*inch, 3.5*inch])
col_table.setStyle(TableStyle([
    ("BACKGROUND",   (0, 0), (-1, 0), TEAL),
    ("TEXTCOLOR",    (0, 0), (-1, 0), WHITE),
    ("FONTNAME",     (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTSIZE",     (0, 0), (-1, -1), 9),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, LIGHT_GRAY]),
    ("GRID",         (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
    ("TOPPADDING",   (0, 0), (-1, -1), 6),
    ("BOTTOMPADDING",(0, 0), (-1, -1), 6),
    ("LEFTPADDING",  (0, 0), (-1, -1), 12),
]))
story.append(col_table)
story.append(PageBreak())

# ── SECTION 2: AI INSIGHTS ───────────────────────────────
story.append(Paragraph("02 — Key Insights", style_section_title))
story.append(HRFlowable(width="100%", thickness=1, color=TEAL))
story.append(Spacer(1, 0.1*inch))
story.append(Paragraph(
    "The following insights were generated by AI after analyzing your cleaned dataset.",
    style_body
))
story.append(Spacer(1, 0.1*inch))

for i, (title, body) in enumerate(insights, 1):
    label = Table([[Paragraph(f"  Insight {i}", style_tag)]], colWidths=[1.2*inch])
    label.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), NAVY),
        ("TOPPADDING", (0,0), (-1,-1), 4),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
    ]))
    story.append(label)
    story.append(Spacer(1, 0.04*inch))
    story.append(Paragraph(title, style_insight_title))
    story.append(Paragraph(body, style_body))
    story.append(Spacer(1, 0.08*inch))

story.append(PageBreak())

# ── SECTION 3: DATA QUALITY FLAGS ────────────────────────
story.append(Paragraph("03 — Data Quality Observations", style_section_title))
story.append(HRFlowable(width="100%", thickness=1, color=TEAL))
story.append(Spacer(1, 0.1*inch))

for i, (title, body) in enumerate(concerns, 1):
    label = Table([[Paragraph(f"  Flag {i}", style_tag)]], colWidths=[0.9*inch])
    label.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#C0392B")),
        ("TOPPADDING", (0,0), (-1,-1), 4),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
    ]))
    story.append(label)
    story.append(Spacer(1, 0.04*inch))
    story.append(Paragraph(title, style_insight_title))
    story.append(Paragraph(body, style_body))
    story.append(Spacer(1, 0.08*inch))

story.append(Spacer(1, 0.2*inch))

# ── SECTION 4: RECOMMENDATION ────────────────────────────
story.append(Paragraph("04 — Recommendation", style_section_title))
story.append(HRFlowable(width="100%", thickness=1, color=TEAL))
story.append(Spacer(1, 0.1*inch))

rec_table = Table([[Paragraph(recommendation or "No specific recommendation generated.", style_body)]],
                  colWidths=[7*inch])
rec_table.setStyle(TableStyle([
    ("BACKGROUND",    (0,0), (-1,-1), LIGHT_GRAY),
    ("LEFTPADDING",   (0,0), (-1,-1), 16),
    ("RIGHTPADDING",  (0,0), (-1,-1), 16),
    ("TOPPADDING",    (0,0), (-1,-1), 14),
    ("BOTTOMPADDING", (0,0), (-1,-1), 14),
    ("LINEAFTER",     (0,0), (0,-1), 4, TEAL),
]))
story.append(rec_table)
story.append(Spacer(1, 0.3*inch))

# ── CLOSING NOTE ─────────────────────────────────────────
story.append(HRFlowable(width="100%", thickness=1, color=NAVY))
story.append(Spacer(1, 0.15*inch))
story.append(Paragraph(
    f"Thank you, {CLIENT_NAME.split()[0]}. It was a pleasure working on this project. "
    "If you have any questions about this report or need further analysis, feel free to reach out. "
    "I look forward to working with you again.",
    style_body
))
story.append(Spacer(1, 0.1*inch))

# Signature / contact block
style_sig_white = ParagraphStyle("SigWhite", fontSize=10,
    textColor=WHITE, fontName="Helvetica", leading=18)
style_sig_white_bold = ParagraphStyle("SigWhiteBold", fontSize=11,
    textColor=TEAL, fontName="Helvetica-Bold", leading=20)

style_sig_name = ParagraphStyle("SigName", fontSize=11,
    textColor=TEAL, fontName="Helvetica-Bold", leading=20)
style_sig_line = ParagraphStyle("SigLine", fontSize=10,
    textColor=WHITE, fontName="Helvetica", leading=18)

sig_content = [
    [Paragraph(BRAND_NAME, style_sig_name)],
    [Paragraph("Data Analyst &amp; Python Developer", style_sig_line)],
    [Paragraph(BRAND_EMAIL, style_sig_line)],
    [Paragraph(BRAND_FIVERR, style_sig_line)],
]

sig_inner = Table(sig_content, colWidths=[6.5*inch])
sig_inner.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#0A0A0A")),
    ("LEFTPADDING",   (0,0), (-1,-1), 20),
    ("RIGHTPADDING",  (0,0), (-1,-1), 20),
    ("TOPPADDING",    (0,0), (-1,-1), 4),
    ("BOTTOMPADDING", (0,0), (-1,-1), 4),
    ("TOPPADDING",    (0,0), (0,0), 14),
    ("BOTTOMPADDING", (0,-1), (0,-1), 14),
]))
story.append(sig_inner)

# ── BUILD ────────────────────────────────────────────────
doc.build(story)
print(f"\n✅ Report saved as: {output_filename}")