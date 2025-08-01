from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import os

class MarketOverviewPDFGenerator:
    def __init__(self, market_data, output_path, lang):
        self.market_data = market_data
        self.output_path = output_path
        self.lang = lang
        
        # Load fonts
        self._register_fonts()

        # Get styles
        self.styles = getSampleStyleSheet()
        self._setup_styles()

    def _register_fonts(self):
        # Register fonts for all languages  
        FONT_DIR = os.path.join(os.path.dirname(__file__), "font")
        
        try:
            # Hindi fonts
            hindi_font_path = os.path.join(FONT_DIR, "NotoSans-Regular.ttf")
            hindi_bold_path = os.path.join(FONT_DIR, "NotoSans-Bold.ttf")
            if os.path.exists(hindi_font_path):
                pdfmetrics.registerFont(TTFont("NotoSansDevanagari", hindi_font_path))
                pdfmetrics.registerFont(TTFont("NotoSansDevanagari-Bold", hindi_bold_path))
            
            # Gujarati fonts
            gujarati_font_path = os.path.join(FONT_DIR, "NotoSansGujarati-Regular.ttf")
            gujarati_bold_path = os.path.join(FONT_DIR, "NotoSansGujarati-Bold.ttf")
            if os.path.exists(gujarati_font_path):
                pdfmetrics.registerFont(TTFont("NotoSansGujarati", gujarati_font_path))
                pdfmetrics.registerFont(TTFont("NotoSansGujarati-Bold", gujarati_bold_path))
        except Exception as e:
            print(f"Error registering fonts: {e}")

    def _setup_styles(self):
        """Setup paragraph styles with proper font selection"""
        # Base font names
        regular_font = self._get_font_name()
        bold_font = self._get_font_name(bold=True)

        self.custom_title = ParagraphStyle(
            "CustomTitle",
            parent=self.styles["Normal"],
            fontSize=16,
            textColor=colors.blue,
            alignment=1,
            fontName=bold_font
        )

        self.custom_subtitle = ParagraphStyle(
            "CustomSubtitle",
            parent=self.styles["Normal"],
            fontSize=12,
            textColor=colors.darkgray,
            alignment=1,
            fontName=regular_font
        )

        self.custom_insights = ParagraphStyle(
            "CustomInsights",
            parent=self.styles["Normal"],
            fontSize=10,
            leading=14,
            spaceAfter=6,
            textColor=colors.black,
            fontName=regular_font
        )

        self.custom_heading = ParagraphStyle(
            "CustomHeading",
            parent=self.styles["Normal"],
            fontSize=12,
            textColor=colors.blue,
            spaceAfter=6,
            fontName=bold_font
        )

        # Table style font should also use the correct language font
        self.table_style_font = regular_font
        self.table_header_font = bold_font

    def _get_font_name(self, bold=False):
        """Get the appropriate font name based on language"""
        if self.lang == 'hindi':
            return "NotoSansDevanagari-Bold" if bold else "NotoSansDevanagari"
        elif self.lang == 'gujarati':
            return "NotoSansGujarati-Bold" if bold else "NotoSansGujarati"
        else:
            # Use built-in ReportLab fonts for English
            return "Helvetica-Bold" if bold else "Helvetica"

    def create_indices_table(self, data):
        table_data = [["Index", "Open", "High", "Low", "Close", "Change", "Change %"]]
        indices = {k: v for k, v in data.items() if k != "_meta"}

        positive_rows = []
        negative_rows = []

        row_num = 1
        for symbol, index_data in indices.items():
            table_data.append([
                str(symbol),
                f"{index_data['Open']:.2f}",
                f"{index_data['High']:.2f}",
                f"{index_data['Low']:.2f}",
                f"{index_data['Close']:.2f}",
                f"{index_data['Change']:.2f}",
                f"{index_data['Change%']:.2f}%",
            ])
            if index_data["Change"] > 0:
                positive_rows.append(row_num)
            elif index_data["Change"] < 0:
                negative_rows.append(row_num)
            row_num += 1

        table = Table(table_data, repeatRows=1, colWidths=[1 * inch] * 7)
        table_style = [
            ("BACKGROUND", (0, 0), (-1, 0), colors.blue),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("FONTNAME", (0, 0), (-1, 0), self.table_header_font),
            ("FONTSIZE", (0, 0), (-1, 0), 10),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
            ("GRID", (0, 0), (-1, -1), 1, colors.black),
            ("FONTSIZE", (0, 1), (-1, -1), 9),
            ("FONTNAME", (0, 1), (-1, -1), self.table_style_font),
        ]

        for row in positive_rows:
            table_style.append(("TEXTCOLOR", (5, row), (6, row), colors.green))
            table_style.append(("FONTNAME", (5, row), (6, row), self.table_header_font))

        for row in negative_rows:
            table_style.append(("TEXTCOLOR", (5, row), (6, row), colors.red))
            table_style.append(("FONTNAME", (5, row), (6, row), self.table_header_font))

        table.setStyle(TableStyle(table_style))
        return table

    def generate(self):
        doc = SimpleDocTemplate(
            self.output_path,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=18,
        )

        story = []

        # Title
        title = Paragraph(
            f"Market Overview Report - {self.market_data['date']}",
            self.custom_title
        )
        story.append(title)
        story.append(Spacer(1, 12))

        # Timestamp
        timestamp = Paragraph(
            f"Generated at: {self.market_data['timestamp']}",
            self.custom_subtitle
        )
        story.append(timestamp)
        story.append(Spacer(1, 24))

        # Insights
        insights_title = Paragraph("Market Insights", self.custom_heading)
        story.append(insights_title)

        insights_paras = self.market_data["insights"].split(". ")
        for para in insights_paras:
            if para.strip():
                para = para.strip()
                if not para.endswith("।") and not para.endswith("."):
                    para += "।" if self.lang in ['hindi', 'gujarati'] else "."
                story.append(Paragraph(para, self.custom_insights))

        story.append(Spacer(1, 18))

        # Table
        table_title = Paragraph("Market Indices", self.custom_heading)
        story.append(table_title)
        story.append(Spacer(1, 6))

        indices_table = self.create_indices_table(self.market_data["market_data"])
        story.append(indices_table)

        doc.build(story)