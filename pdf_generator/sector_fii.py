from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.platypus import Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from datetime import datetime
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import os

class PDFGenerator:
    def __init__(self, lang):
        self.lang = lang
        self._register_fonts()
        self._setup_styles()

    def _register_fonts(self):
        """Register only the custom fonts needed for Hindi/Gujarati"""
        FONT_DIR = os.path.join(os.path.dirname(__file__), "fonts")
        
        try:
            # Register Hindi fonts if they exist
            hindi_font_path = os.path.join(FONT_DIR, "NotoSans-Regular.ttf")
            hindi_bold_path = os.path.join(FONT_DIR, "NotoSans-Bold.ttf")
            if os.path.exists(hindi_font_path):
                pdfmetrics.registerFont(TTFont("NotoSansDevanagari", hindi_font_path))
                pdfmetrics.registerFont(TTFont("NotoSansDevanagari-Bold", hindi_bold_path))
            
            # Register Gujarati fonts if they exist
            gujarati_font_path = os.path.join(FONT_DIR, "NotoSansGujarati-Regular.ttf")
            gujarati_bold_path = os.path.join(FONT_DIR, "NotoSansGujarati-Bold.ttf")
            if os.path.exists(gujarati_font_path):
                pdfmetrics.registerFont(TTFont("NotoSansGujarati", gujarati_font_path))
                pdfmetrics.registerFont(TTFont("NotoSansGujarati-Bold", gujarati_bold_path))
        except Exception as e:
            print(f"Warning: Could not register custom fonts - {e}")

    def _get_font_name(self, bold=False):
        """Get the appropriate font name based on language"""
        if self.lang == 'hindi':
            # Fallback to Times-Roman if Hindi font not registered
            if "NotoSansDevanagari" in pdfmetrics.getRegisteredFontNames():
                return "NotoSansDevanagari-Bold" if bold else "NotoSansDevanagari"
        elif self.lang == 'gujarati':
            # Fallback to Times-Roman if Gujarati font not registered
            if "NotoSansGujarati" in pdfmetrics.getRegisteredFontNames():
                return "NotoSansGujarati-Bold" if bold else "NotoSansGujarati"
        
        # Default to built-in Times fonts for English or fallback
        return "Times-Bold" if bold else "Times-Roman"

    def _setup_styles(self):
        """Setup font styles for the document"""
        self.title_font = self._get_font_name(bold=True)
        self.heading_font = self._get_font_name(bold=True)
        self.body_font = self._get_font_name()
        self.italic_font = self._get_font_name()  # Times has italic variants built-in

    def analyze_sentiment(self, text):
        """Analyze sentiment in stock market text with expanded financial vocabulary"""
        text_lower = text.lower()

        # Expanded positive financial terms
        positive_terms = [
            "positive", "gain", "upward", "buying", "strength", "optimistic",
            "favorable", "growth", "bullish", "rally", "surge", "outperform",
            "upgrade", "support", "rebound", "recovery", "breakthrough",
            "momentum", "accumulation", "dividend", "profit", "earnings",
            "beat", "high", "up",
        ]

        # Expanded negative financial terms
        negative_terms = [
            "decline", "weak", "negative", "fall", "sell", "concern", "downward",
            "cautious", "bearish", "drop", "plunge", "underperform", "downgrade",
            "resistance", "correction", "slump", "recession", "deficit", "loss",
            "miss", "shortfall", "low", "down", "pressure", "volatile",
        ]

        # Check for positive sentiment
        if any(term in text_lower for term in positive_terms):
            return "🟢", colors.green
        # Check for negative sentiment
        elif any(term in text_lower for term in negative_terms):
            return "🔴", colors.red
        # Neutral sentiment
        else:
            return "🔵", colors.blue

    def create_table(self, c, data, headers, x, y, width, col_widths=None):
        """Create a visually appealing formatted table with proper rows and columns"""
        if not col_widths:
            col_widths = [width / len(headers)] * len(headers)

        table_data = [headers] + data
        table = Table(table_data, colWidths=col_widths)

        style = TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.lightblue),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.darkblue),
            ("ALIGN", (0, 0), (-1, 0), "CENTER"),
            ("FONTNAME", (0, 0), (-1, 0), self.heading_font),
            ("FONTSIZE", (0, 0), (-1, 0), 10),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
            ("BACKGROUND", (0, 1), (-1, -1), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("LINEBELOW", (0, 0), (-1, 0), 1.5, colors.darkblue),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (0, 1), (0, -1), "LEFT"),
            ("ALIGN", (1, 1), (-1, -1), "CENTER"),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ])

        for row_num in [2, 4, 6]:
            if row_num < len(table_data):
                style.add("BACKGROUND", (0, row_num), (-1, row_num), colors.whitesmoke)

        for i in range(1, len(table_data)):
            if col_widths and len(col_widths) > 4 and len(table_data[i]) > 4:
                change_col = 4
                try:
                    change_text = table_data[i][change_col]
                    if change_text and "+" in change_text:
                        table_data[i][change_col] = f"▲ {change_text}"
                        style.add("TEXTCOLOR", (change_col, i), (change_col, i), colors.green)
                        style.add("BACKGROUND", (change_col, i), (change_col, i), colors.lightgreen)
                    elif change_text and "-" in change_text:
                        table_data[i][change_col] = f"▼ {change_text}"
                        style.add("TEXTCOLOR", (change_col, i), (change_col, i), colors.red)
                        style.add("BACKGROUND", (change_col, i), (change_col, i), colors.mistyrose)
                    else:
                        table_data[i][change_col] = f"◆ {change_text}"
                        style.add("TEXTCOLOR", (change_col, i), (change_col, i), colors.blue)
                except (IndexError, ValueError, TypeError):
                    pass

            elif col_widths and len(col_widths) > 3 and len(table_data[i]) > 3:
                net_col = 3
                try:
                    net_text = table_data[i][net_col]
                    if net_text and "-" not in str(net_text):
                        table_data[i][net_col] = f"▲ {net_text}"
                        style.add("TEXTCOLOR", (net_col, i), (net_col, i), colors.green)
                        style.add("BACKGROUND", (net_col, i), (net_col, i), colors.lightgreen)
                    else:
                        table_data[i][net_col] = f"▼ {net_text}"
                        style.add("TEXTCOLOR", (net_col, i), (net_col, i), colors.red)
                        style.add("BACKGROUND", (net_col, i), (net_col, i), colors.mistyrose)
                except (IndexError, ValueError, TypeError):
                    pass

        table.setStyle(style)
        table.wrapOn(c, width, 500)
        table.drawOn(c, x, y - table._height)
        return y - table._height - 20

    def format_currency(self, value):
        """Format currency values with commas and prefix"""
        try:
            if isinstance(value, str):
                value = float(value.replace(",", ""))

            abs_value = abs(value)
            prefix = "" if value >= 0 else "-"

            if abs_value >= 10000000000:
                return f"{prefix}₹{abs_value/10000000000:.2f}B"
            elif abs_value >= 10000000:
                return f"{prefix}₹{abs_value/10000000:.2f}Cr"
            elif abs_value >= 100000:
                return f"{prefix}₹{abs_value/100000:.2f}L"
            else:
                return f"{prefix}₹{abs_value:,.2f}"
        except (ValueError, TypeError):
            return str(value)

    def generate_sector_fii_pdf(self, data, pdf_file_path):
        """Generate the PDF report with proper multilingual support"""
        c = canvas.Canvas(pdf_file_path, pagesize=letter)
        width, height = letter
        margin = 50
        available_width = width - 2 * margin
        y_position = height - 50

        # Title with box
        c.setFillColor(colors.lightgrey)
        c.rect(margin - 10, y_position - 10, available_width + 20, 40, fill=1, stroke=0)
        c.setFillColor(colors.black)
        c.setFont(self.title_font, 16)
        c.drawString(margin, y_position, "Sector & FII/DII Report")
        y_position -= 25

        # Timestamp with formatting
        c.setFont(self.italic_font, 10)
        timestamp = datetime.fromisoformat(data["timestamp"]).strftime("%d %B %Y, %I:%M %p")
        c.drawString(margin, y_position, f"Generated on: {timestamp}")
        y_position -= 30

        # 1. Sector Insights with colored bullets
        c.setFillColor(colors.blue)
        c.setFont(self.heading_font, 12)
        c.drawString(margin, y_position, "📌 Sector Insights:")
        y_position -= 20
        c.setFillColor(colors.black)

        c.setFont(self.body_font, 10)
        if "sector_movement" in data and "insight" in data["sector_movement"]:
            for line in data["sector_movement"]["insight"].split("\n"):
                if not line.strip():
                    continue
                bullet, bullet_color = self.analyze_sentiment(line)
                c.setFillColor(bullet_color)
                c.drawString(margin, y_position, bullet)
                c.setFillColor(colors.black)
                c.drawString(margin + 15, y_position, line.strip())
                y_position -= 15
        else:
            c.drawString(margin, y_position, "No sector insights available.")
            y_position -= 15

        # 2. Sector Movement Table
        y_position -= 20
        c.setFillColor(colors.blue)
        c.setFont(self.heading_font, 12)
        c.drawString(margin, y_position, "📊 Sector Movement Summary:")
        y_position -= 20
        c.setFillColor(colors.black)

        headers = ["Sector", "Companies", "Advances", "Declines", "Change (%)"]
        col_widths = [
            available_width * 0.4,
            available_width * 0.15,
            available_width * 0.15,
            available_width * 0.15,
            available_width * 0.15,
        ]

        table_data = []
        if "sector_movement" in data and "data" in data["sector_movement"]:
            for sector in data["sector_movement"]["data"]:
                table_data.append([
                    sector.get("sector_name", "Unknown"),
                    str(sector.get("num_companies", 0)),
                    str(sector.get("advances", 0)),
                    str(sector.get("declines", 0)),
                    f"{sector.get('change_percentage', 0):+.2f}%" if isinstance(sector.get('change_percentage', 0), (int, float)) else "0.00%",
                ])

        if not table_data:
            table_data = [["No data available", "-", "-", "-", "0.00%"]]

        y_position = self.create_table(
            c, table_data, headers, margin, y_position, available_width, col_widths
        )

        if y_position < 250:
            c.showPage()
            y_position = height - 50

        # 3. FII/DII Insights with colored bullets
        c.setFillColor(colors.blue)
        c.setFont(self.heading_font, 12)
        c.drawString(margin, y_position, "📌 FII/DII Insights:")
        y_position -= 20
        c.setFillColor(colors.black)

        c.setFont(self.body_font, 10)
        if "institutional_activity" in data and "insight" in data["institutional_activity"]:
            for line in data["institutional_activity"]["insight"].split("\n"):
                if not line.strip():
                    continue
                bullet, bullet_color = self.analyze_sentiment(line)
                c.setFillColor(bullet_color)
                c.drawString(margin, y_position, bullet)
                c.setFillColor(colors.black)
                c.drawString(margin + 15, y_position, line.strip())
                y_position -= 15
        else:
            c.drawString(margin, y_position, "No institutional activity insights available.")
            y_position -= 15

        # 4. FII/DII Table
        y_position -= 20
        c.setFillColor(colors.blue)
        c.setFont(self.heading_font, 12)
        c.drawString(margin, y_position, "📊 Institutional Activity Summary:")
        y_position -= 20
        c.setFillColor(colors.black)

        headers = ["Entity", "Buy Value", "Sell Value", "Net Value"]
        table_data = []

        if ("institutional_activity" in data and "data" in data["institutional_activity"] 
            and "fii" in data["institutional_activity"]["data"] 
            and "dii" in data["institutional_activity"]["data"]):

            fii = data["institutional_activity"]["data"]["fii"]
            dii = data["institutional_activity"]["data"]["dii"]

            table_data = [
                ["FII", f"INR {self.format_currency(fii.get('buy_value', 0))}", 
                 f"INR {self.format_currency(fii.get('sell_value', 0))}", 
                 f"INR {self.format_currency(fii.get('net_value', 0))}"],
                ["DII", f"INR {self.format_currency(dii.get('buy_value', 0))}", 
                 f"INR {self.format_currency(dii.get('sell_value', 0))}", 
                 f"INR {self.format_currency(dii.get('net_value', 0))}"],
            ]
        else:
            table_data = [
                ["FII", "₹0.00", "₹0.00", "₹0.00"],
                ["DII", "₹0.00", "₹0.00", "₹0.00"],
            ]

        col_widths = [
            available_width * 0.25,
            available_width * 0.25,
            available_width * 0.25,
            available_width * 0.25,
        ]

        y_position = self.create_table(
            c, table_data, headers, margin, y_position, available_width, col_widths
        )

        # Footer
        y_position -= 20
        c.setFont(self.italic_font, 8)
        c.drawString(margin, y_position, "Source: Trendlyne, MoneyControl")
        y_position -= 15
        c.drawString(
            margin,
            y_position,
            "Disclaimer: This report is for informational purposes only and should not be considered as investment advice.",
        )

        c.save()
