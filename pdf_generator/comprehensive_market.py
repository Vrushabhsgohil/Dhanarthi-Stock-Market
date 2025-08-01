import os
import re
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, Union

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class ComprehensiveMarketPDFGenerator:
    """
    Generates a comprehensive market PDF report based on provided data.
    Supports English, Hindi, and Gujarati templates for certain static text.
    """

    SUPPORTED_LANGUAGES = {"english", "hindi", "gujarati"}

    def __init__(self, data: Dict[str, Any], lang: str = "english"):
        """
        :param data: A nested dictionary containing all sections of the market report.
        :param lang: Language code; one of 'english', 'hindi', or 'gujarati'.
        """
        self.data = data or {}
        self.lang = lang if lang in self.SUPPORTED_LANGUAGES else "english"
        self._validate_data_structure()
        self.styles = self._get_base_styles()

        # Static text for each supported language
        self.text_map: Dict[str, Dict[str, str]] = self._build_text_map()

        # Common colors
        self.background_color = colors.white
        self.dark_gray = colors.HexColor("#333333")
        self.header_color = colors.HexColor("#003366")
        self.positive_color = colors.HexColor("#228B22")
        self.negative_color = colors.HexColor("#B22222")
        self.neutral_color = colors.HexColor("#1565C0")
        self.oxford_blue = colors.HexColor("#062747")

        # Font sizes
        self.title_size = 18
        self.heading_size = 12
        self.subheading_size = 10
        self.body_size = 11
        self.table_header_size = 8
        self.table_body_size = 8

        # Timestamp for the report
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Register fonts and create custom paragraph styles
        self.font_normal = "Times-Roman"
        self.font_bold = "Times-Bold"
        self._register_fonts()
        self._create_custom_styles()

    def _validate_data_structure(self) -> None:
        """
        Ensures that self.data is a dict and normalizes certain expected sub-keys 
        into lists to avoid type errors. Logs warnings for missing or unexpected keys.
        """
        if not isinstance(self.data, dict):
            logger.warning("Input data is not a dictionary. Replacing with empty dict.")
            self.data = {}

        # Example normalization: if 'market_overview' is present but 'indices' is a dict, wrap it
        mo = self.data.get("market_overview")
        if isinstance(mo, dict):
            indices = mo.get("indices")
            if isinstance(indices, dict) and "indices" in indices:
                inner = indices["indices"]
                if isinstance(inner, list):
                    mo["indices"] = inner
                else:
                    logger.warning(
                        "market_overview.indices expected a list under 'indices'; "
                        "found %s. Converting to empty list.",
                        type(inner),
                    )
                    mo["indices"] = []
            elif isinstance(indices, dict):
                logger.warning(
                    "market_overview.indices is a dict but missing key 'indices'; converting to empty list."
                )
                mo["indices"] = []

    def _get_base_styles(self) -> Dict[str, ParagraphStyle]:
        """
        Returns a fresh copy of the sample stylesheet so we can add custom styles
        without modifying global state.
        """
        base = getSampleStyleSheet()
        # We'll keep references to a few we use as parents, but not modify them directly.
        return base

    def _build_text_map(self) -> Dict[str, Dict[str, str]]:
        """
        Defines all static labels in each supported language.
        Missing keys in a given language will fall back to English.
        """
        english = {
            "title": "PRE-MARKET REPORT",
            "generated": "Report generated",
            "market_analysis": "MARKET ANALYSIS",
            "market_overview": "MARKET OVERVIEW",
            "key_insights": "Key Insights",
            "index_performance": "Index Performance",
            "sector_movement": "SECTOR MOVEMENT",
            "sector_insights": "Sector Insights",
            "sector_performance": "Sector Performance",
            "top_performers": "TOP PERFORMERS",
            "market_movers": "Market Movers Insights",
            "top_gainers": "Top Gainers",
            "top_losers": "Top Losers",
            "news_highlights": "NEWS HIGHLIGHTS",
            "market_impact": "Market Impact",
            "india_news": "India News",
            "global_news": "Global News",
            "technical_snapshot": "TECHNICAL SNAPSHOT",
            "technical_insights": "Technical Insights",
            "technical_indicators": "Technical Indicators",
            "institutional_activity": "Institutional Activity",
            "institutional_insights": "Institutional Insights",
            "fii_dii_activity": "FII/DII Activity",
            "financial_indicators": "FINANCIAL INDICATORS",
            "market_indicators": "Market Indicators Insights",
            "market_predictions": "MARKET PREDICTIONS",
            "market_summary": "MARKET SUMMARY",
            "disclaimer": "DISCLAIMER: This report is for informational purposes only...",
            "positive": "Positive/Bullish",
            "negative": "Negative/Bearish",
            "neutral": "Neutral/Info",
        }
        hindi = {
            "generated": "रिपोर्ट जनरेट की गई",
            "disclaimer": "अस्वीकरण: यह रिपोर्ट केवल सूचनात्मक उद्देश्यों के लिए है...",
            "positive": "सकारात्मक/बुलिश",
            "negative": "नकारात्मक/बेयरिश",
            "neutral": "तटस्थ/जानकारी",
        }
        gujarati = {
            "generated": "રિપોર્ટ જનરેટ કરવામાં આવી",
            "disclaimer": "ડિસ્ક્લેમર: આ રિપોર્ટ ફક્ત માહિતી માટે છે...",
            "positive": "પોઝિટિવ/બુલિશ",
            "negative": "નેગેટિવ/બેરિશ",
            "neutral": "ન્યુટ્રલ/ઇન્ફો",
        }
        return {"english": english, "hindi": hindi, "gujarati": gujarati}

    def _register_fonts(self):
        FONT_DIR = os.path.join(os.path.dirname(__file__), "fonts")
        try:
            pdfmetrics.registerFont(
                TTFont('NunitoSans', os.path.join(FONT_DIR, 'NotoSansDevanagari-Regular.ttf')))
            pdfmetrics.registerFont(
                TTFont('NunitoSans-Bold', os.path.join(FONT_DIR, 'NotoSansDevanagari-Bold.ttf')))
            self.font_normal = "NunitoSans"
            self.font_bold = "NunitoSans-Bold"
        except Exception as e:
            logger.warning(
                f"English fonts not found, falling back to Times-Roman: {e}")
            self.font_normal = "Times-Roman"
            self.font_bold = "Times-Bold"

        try:
            if self.lang == 'hindi':
                hindi_font_path = os.path.join(FONT_DIR, "Mukta-Regular.ttf")
                hindi_bold_path = os.path.join(FONT_DIR, "Mukta-Bold.ttf")
                if os.path.exists(hindi_font_path):
                    pdfmetrics.registerFont(
                        TTFont("Mukta", hindi_font_path))
                    pdfmetrics.registerFont(
                        TTFont("Mukta-Bold", hindi_bold_path))
                    self.font_normal = "Mukta"
                    self.font_bold = "Mukta-Bold"
                else:
                    logger.warning(
                        "Hindi fonts not found, falling back to English fonts")
        except Exception as e:
            logger.error(f"Error registering Hindi fonts: {e}")
            raise

    def _create_custom_styles(self) -> None:
        """
        Builds a set of custom paragraph styles on top of our base stylesheet.
        """
        s = self.styles

        # Body text for market commentary
        s.add(
            ParagraphStyle(
                name="MarketBodyText",
                parent=s["Normal"],
                fontName=self.font_normal,
                fontSize=self.body_size,
                leading=self.body_size * 1.5,
                textColor=self.dark_gray,
                spaceBefore=2,
                spaceAfter=2,
            )
        )

        # Subtitle / center-aligned section titles
        s.add(
            ParagraphStyle(
                name="MarketSubtitle",
                parent=s["MarketBodyText"],
                fontName=self.font_bold,
                fontSize=12,
                textColor=self.neutral_color,
                alignment=TA_CENTER,
                spaceBefore=0,
                spaceAfter=8,
            )
        )

        # Main report title (centered)
        s.add(
            ParagraphStyle(
                name="MarketTitleStyle",
                parent=s["Heading1"],
                fontName=self.font_bold,
                fontSize=self.title_size,
                leading=self.title_size * 1.5,
                textColor=self.header_color,
                alignment=TA_CENTER,
                spaceAfter=12,
            )
        )

        # Section headers (left-aligned)
        s.add(
            ParagraphStyle(
                name="MarketSectionHeader",
                parent=s["Heading2"],
                fontName=self.font_bold,
                fontSize=self.heading_size,
                leading=self.heading_size * 1.5,
                textColor=self.header_color,
                spaceBefore=12,
                spaceAfter=6,
            )
        )

        # Sub-section headers
        s.add(
            ParagraphStyle(
                name="MarketSubHeader",
                parent=s["Heading3"],
                fontName=self.font_bold,
                fontSize=self.subheading_size,
                leading=self.subheading_size * 1.5,
                textColor=self.header_color,
                spaceBefore=8,
                spaceAfter=4,
            )
        )

        # Bullet points for commentary
        s.add(
            ParagraphStyle(
                name="MarketBulletPoint",
                parent=s["Normal"],
                fontName=self.font_normal,
                fontSize=self.body_size,
                leading=self.body_size * 1.5,
                textColor=self.dark_gray,
                leftIndent=12,
                bulletIndent=0,
                bulletFontName=self.font_bold,
                bulletFontSize=self.body_size,
                spaceBefore=2,
                spaceAfter=2,
            )
        )

        # Table header cells
        s.add(
            ParagraphStyle(
                name="MarketTableHeader",
                parent=s["Normal"],
                fontName=self.font_bold,
                fontSize=self.table_header_size,
                alignment=TA_CENTER,
                textColor=colors.white,
            )
        )

        # Table body cells
        s.add(
            ParagraphStyle(
                name="MarketTableCell",
                parent=s["Normal"],
                fontName=self.font_normal,
                fontSize=self.table_body_size,
                alignment=TA_CENTER,
                textColor=self.dark_gray,
            )
        )

        # Color legend at the top
        s.add(
            ParagraphStyle(
                name="ColorLegendStyle",
                parent=s["Normal"],
                fontName=self.font_normal,
                fontSize=self.body_size - 1,
                alignment=TA_CENTER,
                textColor=self.dark_gray,
                spaceBefore=10,
                spaceAfter=10,
            )
        )

    def _get_text(self, key: str) -> str:
        """
        Retrieves the text for 'key' in the selected language, falling back to English.
        """
        eng_dict = self.text_map["english"]
        lang_dict = self.text_map.get(self.lang, {})
        return lang_dict.get(key, eng_dict.get(key, ""))

    def _process_newlines(self, text: Any) -> List[str]:
        """
        Splits a block of text (or list of strings) on newline markers ('\n' or '\\n') or pipe ('|') symbols.
        Returns a clean list of non-empty lines.
        """
        if not text:
            return []

        lines: List[str] = []
        if isinstance(text, (list, tuple)):
            for item in text:
                if isinstance(item, str):
                    parts = re.split(r"\r?\n|\\n|\|", item)  # Add the pipe symbol as a delimiter
                    lines.extend([ln.strip() for ln in parts if ln.strip()])
                else:
                    lines.append(str(item).strip())
        elif isinstance(text, str):
            parts = re.split(r"\r?\n|\\n|\|", text)  # Same for a single string
            lines = [ln.strip() for ln in parts if ln.strip()]
        else:
            lines = [str(text).strip()]

        return lines

    def _clean_text(self, text: str) -> str:
        """
        Cleans up markdown-like bold markers (**text** → <b>text</b>), removes leading
        bullets, and strips stray asterisks. Also, handle '|' as a paragraph separator.
        """
        if not text:
            return ""
        
        # Convert **bold** into <b>bold</b>
        text = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", text).strip()
        
        # Handle pipe symbol as a separator for new points
        text = text.replace("|", "<br/>")  # Treat '|' as a line break
        
        # Remove bullet characters at start
        if text.startswith(("-", "•", "→","|")):
            text = text[1:].strip()
        
        # Remove any remaining asterisks
        return text.replace("*", "").strip()


    def _get_sentiment_color(self, text: str) -> colors.Color:
        """
        Infers sentiment color based on presence of positive or negative keywords.
        Defaults to neutral if none found.
        """
        t_lower = text.lower()
        positives = ["positive", "gain", "up", "bullish", "rise", "advance", "surge", "growth", "high", "outperform", "strength"]
        negatives = ["negative", "decline", "down", "bearish", "drop", "fall", "loss", "underperform", "weak", "risk", "caution"]

        for w in positives:
            if w in t_lower:
                return self.positive_color
        for w in negatives:
            if w in t_lower:
                return self.negative_color
        return self.neutral_color


    
    def _add_title(self, story: List[Any]) -> None:
        """
        Adds the main title and generation timestamp to the PDF.
        """
        title_text = self._get_text("title")
        generated_label = self._get_text("generated")
        # Title
        story.append(Paragraph(title_text, self.styles["MarketTitleStyle"]))
        # Timestamp (centered, smaller font)
        timestamp_para = (
            f'<para alignment="center">'
            f'<font size="{self.body_size}" color="#666666">'
            f'{generated_label}: {self.timestamp}'
            f'</font></para>'
        )
        story.append(Paragraph(timestamp_para, self.styles["MarketBodyText"]))
        story.append(Spacer(1, 12))

    def _add_color_legend(self, story: List[Any]) -> None:
        """
        Adds a small color legend for Positive, Negative, Neutral.
        """
        pos_label = self._get_text("positive")
        neg_label = self._get_text("negative")
        neu_label = self._get_text("neutral")

        data = [
            [
                Paragraph(f'<font color="{self.positive_color.hexval()}">■</font> {pos_label}',
                          self.styles["ColorLegendStyle"]),
                Paragraph(f'<font color="{self.negative_color.hexval()}">■</font> {neg_label}',
                          self.styles["ColorLegendStyle"]),
                Paragraph(f'<font color="{self.neutral_color.hexval()}">■</font> {neu_label}',
                          self.styles["ColorLegendStyle"]),
            ]
        ]
        tbl = Table(data, colWidths=[2.2 * inch, 2.2 * inch, 2.2 * inch])
        tbl.setStyle(
            TableStyle(
                [
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("BACKGROUND", (0, 0), (-1, -1), self.background_color),
                    ("LINEBELOW", (0, 0), (-1, 0), 0.5, self.oxford_blue),
                    ("LEFTPADDING", (0, 0), (-1, -1), 3),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ]
            )
        )
        story.append(tbl)
        story.append(Spacer(1, 12))


    def _format_currency(self, value: Any, include_symbol: bool = True) -> (str, colors.Color):
        """
        Attempts to convert 'value' to a float, format with two decimals and thousands separators.
        Prepends '+' or '-' based on sign. Returns a tuple of (formatted_string, color).
        """
        try:
            # Strip out common currency symbols and commas
            raw = str(value).replace(",", "").replace("₹", "").replace("$", "").strip()
            num = float(raw)
            symbol = "INR " if include_symbol else ""
            abs_str = f"{abs(num):,.2f}"
            if num > 0:
                return f"+{symbol}{abs_str}", self.positive_color
            if num < 0:
                return f"-{symbol}{abs_str}", self.negative_color
            return f"{symbol}{abs_str}", self.neutral_color
        except (ValueError, TypeError):
            # If parsing fails, just return original text in neutral color
            return str(value), self.neutral_color

    def _format_percentage(self, value: Any) -> (str, colors.Color):
        """
        Attempts to convert 'value' to a float percentage. Prepends '+' or '-' accordingly.
        Returns a tuple of (formatted_percentage_str, color).
        """
        try:
            raw = str(value).replace("%", "").strip()
            num = float(raw)
            abs_str = f"{abs(num):.2f}%"
            if num > 0:
                return f"+{abs_str}", self.positive_color
            if num < 0:
                return f"-{abs_str}", self.negative_color
            return abs_str, self.neutral_color
        except (ValueError, TypeError):
            return str(value), self.neutral_color

    def _create_table_style(self) -> TableStyle:
        """
        Returns a consistent TableStyle for all data tables.
        """
        return TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), self.header_color),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), self.font_bold),
                ("FONTSIZE", (0, 0), (-1, 0), self.table_header_size),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTNAME", (0, 1), (-1, -1), self.font_normal),
                ("FONTSIZE", (0, 1), (-1, -1), self.table_body_size),
                ("LINEBELOW", (0, 0), (-1, 0), 1, self.header_color),
                ("LINEBELOW", (0, 1), (-1, -1), 0.5, self.oxford_blue),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )

    def _safely_add_section(func):
        """
        Decorator around each _add_* method so that exceptions are caught and logged,
        ensuring that one bad section won’t abort the entire PDF creation.
        """
        def wrapper(self, story: List[Any]) -> None:
            try:
                func(self, story)
            except Exception as e:
                logger.error(f"Error in section {func.__name__}: {e}", exc_info=True)

        return wrapper

    @_safely_add_section
    def _add_predictions(self, story: List[Any]) -> None:
        """
        Adds the 'Market Predictions' section if data is present.
        """
        preds_data = self.data.get("market_prediction", {}).get("market_prediction", "")
        lines = self._process_newlines(preds_data)
        if not lines:
            logger.info("Skipping Market Predictions: no data provided.")
            return

        story.append(Paragraph(self._get_text("market_predictions"), self.styles["MarketSectionHeader"]))
        for raw_line in lines:
            txt = self._clean_text(raw_line)
            if not txt:
                continue
            color = self._get_sentiment_color(txt)
            bullet_para = (
                f'<para alignment="left">'
                f'<font size="17" color="{color.hexval()}">•</font> {txt}'
                f'</para>'
            )
            story.append(Paragraph(bullet_para, self.styles["MarketBulletPoint"]))
        story.append(Spacer(1, 8))

    @_safely_add_section
    def _add_market_analysis(self, story: List[Any]) -> None:
        """
        Adds the 'Market Analysis' section if present.
        """
        ma_text = self.data.get("market_analysis", {}).get("market_analysis", "")
        lines = self._process_newlines(ma_text)
        if not lines:
            logger.info("Skipping Market Analysis: no data provided.")
            return

        story.append(Paragraph(self._get_text("market_analysis"), self.styles["MarketSectionHeader"]))
        for raw_line in lines:
            txt = self._clean_text(raw_line)
            if not txt:
                continue
            color = self._get_sentiment_color(txt)
            bullet_para = (
                f'<para alignment="left">'
                f'<font size="17" color="{color.hexval()}">•</font> {txt}'
                f'</para>'
            )
            story.append(Paragraph(bullet_para, self.styles["MarketBulletPoint"]))
        story.append(Spacer(1, 8))

    @_safely_add_section
    def _add_market_overview(self, story: List[Any]) -> None:
        """
        Adds the 'Market Overview' section, including key insights and index performance.
        """
        story.append(Paragraph(self._get_text("market_overview"), self.styles["MarketSectionHeader"]))

        overview = self.data.get("market_overview", {})
        if not isinstance(overview, dict):
            logger.warning("market_overview expected a dict, got %s. Skipping section.", type(overview))
            return

        # Key Insights
        insights = overview.get("insights", "")
        lines = self._process_newlines(insights)
        if lines:
            story.append(Paragraph(self._get_text("key_insights"), self.styles["MarketSubHeader"]))
            for raw_line in lines:
                txt = self._clean_text(raw_line)
                if not txt:
                    continue
                color = self._get_sentiment_color(txt)
                bullet_para = (
                    f'<para alignment="left">'
                    f'<font size="17" color="{color.hexval()}">•</font> {txt}'
                    f'</para>'
                )
                story.append(Paragraph(bullet_para, self.styles["MarketBulletPoint"]))
            story.append(Spacer(1, 9))
        else:
            logger.info("No key insights under Market Overview.")

        # Index Performance Table
        indices = overview.get("indices", [])
        if isinstance(indices, list) and indices:
            story.append(Paragraph(self._get_text("index_performance"), self.styles["MarketSubHeader"]))

            table_data = [
                ["Index", "Last Price", "Change %", "Change"]
            ]
            for idx in indices:
                try:
                    name = idx.get("name", "")
                    ltp, ltp_col = self._format_currency(idx.get("ltp", 0), include_symbol=False)
                    pct, pct_col = self._format_percentage(idx.get("day_change_percent", 0))
                    chg, chg_col = self._format_currency(idx.get("day_change", 0), include_symbol=False)

                    table_data.append(
                        [
                            name,
                            Paragraph(f'<font color="{ltp_col.hexval()}">{ltp}</font>', self.styles["MarketTableCell"]),
                            Paragraph(f'<font color="{pct_col.hexval()}">{pct}</font>', self.styles["MarketTableCell"]),
                            Paragraph(f'<font color="{chg_col.hexval()}">{chg}</font>', self.styles["MarketTableCell"]),
                        ]
                    )
                except Exception as e:
                    logger.warning("Skipping malformed index entry (%s): %s", idx, e)

            tbl = Table(table_data, colWidths=[2.2 * inch, 1.5 * inch, 1.2 * inch, 1.2 * inch])
            tbl.setStyle(self._create_table_style())
            story.append(tbl)
            story.append(Spacer(1, 8))
        else:
            logger.info("No indices to display under Market Overview.")

    @_safely_add_section
    def _add_sector_movement(self, story: List[Any]) -> None:
        """
        Adds the 'Sector Movement' section, including insights and a performance table.
        """
        sm_section = self.data.get("sector_movement", {})
        # JSON might be nested as { "sector_movement": {...} }
        if "sector_movement" in sm_section and isinstance(sm_section, dict):
            sm_section = sm_section["sector_movement"]

        if not isinstance(sm_section, dict) or not sm_section:
            logger.info("Skipping Sector Movement: no data provided.")
            return

        story.append(Paragraph(self._get_text("sector_movement"), self.styles["MarketSectionHeader"]))

        # Sector Insights
        insights = sm_section.get("insight", "")
        lines = self._process_newlines(insights)
        if lines:
            story.append(Paragraph(self._get_text("sector_insights"), self.styles["MarketSubHeader"]))
            for raw_line in lines:
                txt = self._clean_text(raw_line)
                if not txt:
                    continue
                color = self._get_sentiment_color(txt)
                bullet_para = (
                    f'<para alignment="left">'
                    f'<font size="17" color="{color.hexval()}">•</font> {txt}'
                    f'</para>'
                )
                story.append(Paragraph(bullet_para, self.styles["MarketBulletPoint"]))
            story.append(Spacer(1, 9))
        else:
            logger.info("No sector insights provided.")

        # Sector Performance Table
        data_list = sm_section.get("data", [])
        if isinstance(data_list, list) and data_list:
            story.append(Paragraph(self._get_text("sector_performance"), self.styles["MarketSubHeader"]))
            table_data = [["Sector", "Change %", "Advancing", "Declining", "Total"]]

            for sct in data_list:
                try:
                    sector_name = sct.get("sector_name", "")
                    pct, pct_color = self._format_percentage(sct.get("day_change_pct", 0))
                    advances = str(sct.get("advances", ""))
                    declines = str(sct.get("declines", ""))
                    total = str(sct.get("num_companies", ""))

                    table_data.append(
                        [
                            sector_name,
                            Paragraph(f'<font color="{pct_color.hexval()}">{pct}</font>', self.styles["MarketTableCell"]),
                            advances,
                            declines,
                            total,
                        ]
                    )
                except Exception as e:
                    logger.warning("Skipping malformed sector entry (%s): %s", sct, e)

            tbl = Table(table_data, colWidths=[2.2 * inch, 1.0 * inch, 1.0 * inch, 1.0 * inch, 0.8 * inch])
            tbl.setStyle(self._create_table_style())
            story.append(tbl)
            story.append(Spacer(1, 8))
        else:
            logger.info("No sector performance data provided.")

    @_safely_add_section
    def _add_top_performers(self, story: List[Any]) -> None:
        """
        Adds the 'Top Performers' section, including top gainers and top losers.
        """
        tp_section = self.data.get("top_performers", {})
        if not isinstance(tp_section, dict) or not tp_section:
            logger.info("Skipping Top Performers: no data provided.")
            return

        story.append(Paragraph(self._get_text("top_performers"), self.styles["MarketSectionHeader"]))

        # Market Movers Insight
        insight = tp_section.get("insight", "")
        lines = self._process_newlines(insight)
        if lines:
            story.append(Paragraph(self._get_text("market_movers"), self.styles["MarketSubHeader"]))
            for raw_line in lines:
                txt = self._clean_text(raw_line)
                if not txt:
                    continue
                color = self._get_sentiment_color(txt)
                bullet_para = (
                    f'<para alignment="left">'
                    f'<font size="17" color="{color.hexval()}">•</font> {txt}'
                    f'</para>'
                )
                story.append(Paragraph(bullet_para, self.styles["MarketBulletPoint"]))
            story.append(Spacer(1, 9))
        else:
            logger.info("No Market Movers insights provided.")

        # Top Gainers
        gainers = tp_section.get("top_gainers", [])
        if isinstance(gainers, list) and gainers:
            story.append(Paragraph(self._get_text("top_gainers"), self.styles["MarketSubHeader"]))
            table_data = [["Company", "Price", "Change", "Change %"]]

            for g in gainers:
                try:
                    name = g.get("company_name", "")
                    price, price_color = self._format_currency(g.get("LTP", 0))
                    change, change_color = self._format_currency(g.get("price_change", 0))
                    pct, pct_color = self._format_percentage(g.get("percentage_change", 0))

                    table_data.append(
                        [
                            name,
                            Paragraph(f'<font color="{price_color.hexval()}">{price}</font>', self.styles["MarketTableCell"]),
                            Paragraph(f'<font color="{change_color.hexval()}">{change}</font>', self.styles["MarketTableCell"]),
                            Paragraph(f'<font color="{pct_color.hexval()}">{pct}</font>', self.styles["MarketTableCell"]),
                        ]
                    )
                except Exception as e:
                    logger.warning("Skipping malformed top gainer entry (%s): %s", g, e)

            tbl = Table(table_data, colWidths=[2.2 * inch, 1.2 * inch, 1.2 * inch, 1.2 * inch])
            tbl.setStyle(self._create_table_style())
            story.append(tbl)
            story.append(Spacer(1, 7))
        else:
            logger.info("No top gainers data provided.")

        # Top Losers
        losers = tp_section.get("top_losers", [])
        if isinstance(losers, list) and losers:
            story.append(Paragraph(self._get_text("top_losers"), self.styles["MarketSubHeader"]))
            table_data = [["Company", "Price", "Change", "Change %"]]

            for l in losers:
                try:
                    name = l.get("company_name", "")
                    price, price_color = self._format_currency(l.get("LTP", 0))
                    change, change_color = self._format_currency(l.get("price_change", 0))
                    pct, pct_color = self._format_percentage(l.get("percentage_change", 0))

                    table_data.append(
                        [
                            name,
                            Paragraph(f'<font color="{price_color.hexval()}">{price}</font>', self.styles["MarketTableCell"]),
                            Paragraph(f'<font color="{change_color.hexval()}">{change}</font>', self.styles["MarketTableCell"]),
                            Paragraph(f'<font color="{pct_color.hexval()}">{pct}</font>', self.styles["MarketTableCell"]),
                        ]
                    )
                except Exception as e:
                    logger.warning("Skipping malformed top loser entry (%s): %s", l, e)

            tbl = Table(table_data, colWidths=[2.2 * inch, 1.2 * inch, 1.2 * inch, 1.2 * inch])
            tbl.setStyle(self._create_table_style())
            story.append(tbl)
            story.append(Spacer(1, 8))
        else:
            logger.info("No top losers data provided.")
        

    @_safely_add_section
    def _add_news_highlights(self, story: List[Any]) -> None:
        """
        Adds the 'News Highlights' section, including market impact, India & global news.
        """
        news_data = self.data.get("news_data", {})
        
        if not isinstance(news_data, dict) or not news_data:
            logger.info("Skipping News Highlights: no data provided.")
            return

        story.append(Paragraph(self._get_text("news_highlights"), self.styles["MarketSectionHeader"]))

        # Market Impact
        impact = news_data.get("news_impact", [])
        if impact:
            lines = self._process_newlines(impact)
            story.append(Paragraph(self._get_text("market_impact"), self.styles["MarketSubHeader"]))
            for raw_line in lines:
                txt = self._clean_text(raw_line)
                if not txt:
                    continue
                color = self._get_sentiment_color(txt)
                bullet_para = (
                    f'<para alignment="left">'
                    f'<font size="17" color="{color.hexval()}">•</font> {txt}'
                    f'</para>'
                )
                story.append(Paragraph(bullet_para, self.styles["MarketBulletPoint"]))
            story.append(Spacer(1, 9))
        else:
            logger.info("No Market Impact provided in News Highlights.")

        # India News vs Global News (two-column table)
        india = news_data.get("india_news", [])
        globaln = news_data.get("global_news", [])
        
        if (isinstance(india, list) and india) or (isinstance(globaln, list) and globaln):
            header = [self._get_text("india_news"), self._get_text("global_news")]
            data_rows = [header]
            max_len = max(len(india) if isinstance(india, list) else 0, len(globaln) if isinstance(globaln, list) else 0)
            for i in range(max_len):
                left = india[i] if i < len(india) else ""
                right = globaln[i] if i < len(globaln) else ""
                left_txt = f"• {self._clean_text(left)}" if left else ""
                right_txt = f"• {self._clean_text(right)}" if right else ""
                data_rows.append(
                    [
                        Paragraph(left_txt, self.styles["MarketBodyText"]),
                        Paragraph(right_txt, self.styles["MarketBodyText"]),
                    ]
                )

            tbl = Table(data_rows, colWidths=[3.2 * inch, 3.2 * inch])
            tbl_style = TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), self.header_color),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), self.font_bold),
                    ("FONTSIZE", (0, 0), (-1, 0), self.table_header_size),
                    ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                    ("LINEBELOW", (0, 0), (-1, 0), 1, self.header_color),
                    ("LINEBELOW", (0, 1), (-1, -1), 0.5, self.oxford_blue),
                    ("LEFTPADDING", (0, 0), (-1, -1), 3),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ]
            )
            tbl.setStyle(tbl_style)
            story.append(tbl)
            story.append(Spacer(1, 8))
        else:
            logger.info("No India News or Global News provided under News Highlights.")

    @_safely_add_section
    def _add_institutional_activity(self, story: List[Any]) -> None:
        """
        Adds the 'Institutional Activity' section (FII/DII) if data is provided.
        """
        ia = self.data.get("institutional_activity", {})
        if not isinstance(ia, dict) or not ia:
            logger.info("Skipping Institutional Activity: no data provided.")
            return

        story.append(Paragraph(self._get_text("institutional_activity"), self.styles["MarketSectionHeader"]))

        # Institutional Insights
        insight = ia.get("insights", "")
        lines = self._process_newlines(insight)
        if lines:
            story.append(Paragraph(self._get_text("institutional_insights"), self.styles["MarketSubHeader"]))
            for raw_line in lines:
                txt = self._clean_text(raw_line)
                if not txt:
                    continue
                color = self._get_sentiment_color(txt)
                bullet_para = (
                    f'<para alignment="left">'
                    f'<font size="17" color="{color.hexval()}">•</font> {txt}'
                    f'</para>'
                )
                story.append(Paragraph(bullet_para, self.styles["MarketBulletPoint"]))
            story.append(Spacer(1, 5))
        else:
            logger.info("No Institutional Insights provided.")

        # FII/DII Table
        data = ia.get("data", {})
        if isinstance(data, dict) and data:
            story.append(Paragraph(self._get_text("fii_dii_activity"), self.styles["MarketSubHeader"]))
            table_data = [["Category", "Buy", "Sell", "Net"]]

            for party in ("fii", "dii"):
                party_data = data.get(party, {})
                if not isinstance(party_data, dict):
                    logger.warning("Expected dict for %s activity, got %s.", party, type(party_data))
                    continue

                try:
                    buy, _ = self._format_currency(party_data.get("buy_value", 0), include_symbol=False)
                    sell, _ = self._format_currency(party_data.get("sell_value", 0), include_symbol=False)
                    net, net_color = self._format_currency(party_data.get("net_value", 0), include_symbol=False)
                    table_data.append(
                        [
                            party.upper(),
                            buy,
                            sell,
                            Paragraph(f'<font color="{net_color.hexval()}">{net}</font>', self.styles["MarketTableCell"]),
                        ]
                    )
                except Exception as e:
                    logger.warning("Skipping malformed %s data: %s", party, e)

            if len(table_data) > 1:
                tbl = Table(table_data, colWidths=[1.5 * inch] * 4)
                tbl.setStyle(self._create_table_style())
                story.append(tbl)
            else:
                story.append(Paragraph("No institutional activity data available.", self.styles["MarketBodyText"]))
        else:
            logger.info("No data under 'institutional_activity' for FII/DII.")

    @_safely_add_section
    def _add_technical_snapshot(self, story: List[Any]) -> None:
        """
        Adds the 'Technical Snapshot' section, with insights and an indicators table.
        """
        technical = self.data.get("technical_data", {})
        if not isinstance(technical, dict) or not technical:
            logger.info("Skipping Technical Snapshot: no data provided.")
            return

        story.append(Paragraph(self._get_text("technical_snapshot"), self.styles["MarketSectionHeader"]))

        # Technical Insights
        insights = technical.get("insights", "")
        lines = self._process_newlines(insights)
        if lines:
            story.append(Paragraph(self._get_text("technical_insights"), self.styles["MarketSubHeader"]))
            for raw_line in lines:
                txt = self._clean_text(raw_line)
                if not txt:
                    continue
                color = self._get_sentiment_color(txt)
                bullet_para = (
                    f'<para alignment="left">'
                    f'<font size="17" color="{color.hexval()}">•</font> {txt}'
                    f'</para>'
                )
                story.append(Paragraph(bullet_para, self.styles["MarketBulletPoint"]))
        else:
            logger.info("No Technical Insights provided.")

        story.append(Spacer(1, 12))

        # Technical Indicators Table
        snapshot = technical.get("snapshot", {})
        if isinstance(snapshot, dict) and snapshot:
            story.append(Paragraph(self._get_text("technical_indicators"), self.styles["MarketSubHeader"]))
            table_data = [["Category", "Index", "Close", "Support", "RSI", "MACD", "Signal", "ATR"]]
            spans = []
            row_idx = 1

            for category, indices in snapshot.items():
                if not isinstance(indices, dict):
                    logger.warning("Expected dict of indicators under category '%s', got %s", category, type(indices))
                    continue
                start_row = row_idx
                for idx_name, values in indices.items():
                    try:
                        close, close_color = self._format_currency(values.get("close", 0))
                        support, support_color = self._format_currency(values.get("support", 0))
                        rsi = f"{float(values.get('rsi', 0)):.2f}"
                        macd_line = float(values.get("macd", {}).get("line", 0))
                        macd_signal = float(values.get("macd", {}).get("signal", 0))
                        atr = f"{float(values.get('atr', 0)):.2f}"

                        table_data.append(
                            [
                                category,
                                idx_name,
                                Paragraph(f'<font color="{close_color.hexval()}">{close}</font>', self.styles["MarketTableCell"]),
                                Paragraph(f'<font color="{support_color.hexval()}">{support}</font>', self.styles["MarketTableCell"]),
                                rsi,
                                f"{macd_line:.2f}",
                                f"{macd_signal:.2f}",
                                atr,
                            ]
                        )
                        row_idx += 1
                    except Exception as e:
                        logger.warning("Skipping malformed technical indicator entry (%s → %s): %s", category, idx_name, e)

                # If there are multiple rows under this category, span the Category column
                if row_idx - start_row > 1:
                    spans.append(("SPAN", (0, start_row), (0, row_idx - 1)))

            tbl = Table(
                table_data,
                colWidths=[1.3 * inch, 1.3 * inch, 1.0 * inch, 1.0 * inch, 0.7 * inch, 0.9 * inch, 0.9 * inch, 0.8 * inch],
            )
            style = self._create_table_style()
            for sp in spans:
                style.add(*sp)
            tbl.setStyle(style)
            story.append(tbl)
            story.append(Spacer(1, 8))
        else:
            logger.info("No technical indicators snapshot provided.")
    
    @_safely_add_section
    def _add_financial_indicators(self, story: List[Any]) -> None:
        """
        Adds the 'Financial Indicators' section with any provided insights and a table of indicators.
        """
        fi_block = self.data.get("financial_indicators", {})
        if not isinstance(fi_block, dict) or not fi_block:
            logger.info("Skipping Financial Indicators: no data provided.")
            return

        story.append(Paragraph(self._get_text("financial_indicators"), self.styles["MarketSectionHeader"]))

        # Market Indicators Insights (if present under 'insights')
        insights_block = fi_block.get("insights", [])
        if isinstance(insights_block, list) and insights_block:
            story.append(Paragraph(self._get_text("market_indicators"), self.styles["MarketSubHeader"]))
            for raw_line in insights_block:
                txt = self._clean_text(raw_line)
                if not txt:
                    continue
                color = self._get_sentiment_color(txt)
                bullet_para = (
                    f'<para alignment="left">'
                    f'<font size="17" color="{color.hexval()}">•</font> {txt}'
                    f'</para>'
                )
                story.append(Paragraph(bullet_para, self.styles["MarketBulletPoint"]))
            story.append(Spacer(1, 9))
        else:
            logger.info("No insights under Financial Indicators.")

        # Build table of each indicator except 'insights'
        data = fi_block.get("data", {})
        if isinstance(data, dict) and data:
            table_data = [["Indicator", "Value", "Change", "Status"]]
            for key, dat in data.items():
                if not isinstance(dat, dict):
                    logger.warning("Expected a dict for financial indicator '%s', got %s", key, type(dat))
                    continue

                try:
                    # Get values for the financial indicator
                    raw_val = dat.get("value", "N/A")
                    val_str, val_color = (
                        self._format_currency(raw_val) if isinstance(raw_val, (int, float, str))
                        else (str(raw_val), self.neutral_color)
                    )

                    # Format percent change if present
                    if "percent_change" in dat:
                        raw_pct = dat.get("percent_change", "N/A")
                        pct_str, pct_color = self._format_percentage(raw_pct)
                    else:
                        pct_str, pct_color = "N/A", self.neutral_color

                    status = dat.get("remarks", "N/A")

                    # Add row to the table data
                    table_data.append(
                        [
                            key,
                            Paragraph(f'<font color="{val_color.hexval()}">{val_str}</font>', self.styles["MarketTableCell"]),
                            Paragraph(f'<font color="{pct_color.hexval()}">{pct_str}</font>', self.styles["MarketTableCell"]),
                            status,
                        ]
                    )
                except Exception as e:
                    logger.warning("Skipping malformed financial indicator '%s': %s", key, e)

            # Create the table with the collected data
            tbl = Table(table_data, colWidths=[2 * inch, 1.8 * inch, 1.2 * inch, 1.5 * inch])
            tbl.setStyle(self._create_table_style())
            story.append(tbl)
            story.append(Spacer(1, 8))
        else:
            logger.info("No financial indicators data found.")


    @_safely_add_section
    def _add_summary(self, story: List[Any]) -> None:
        """
        Adds the 'Market Summary' section, bullet-point style.
        """
        summary_block = self.data.get("market_summary", {}).get("market_summary", "")
        lines = self._process_newlines(summary_block)
        if not lines:
            logger.info("Skipping Market Summary: no data provided.")
            return

        story.append(Spacer(1, 8))
        story.append(Paragraph(self._get_text("market_summary"), self.styles["MarketSectionHeader"]))

        for raw_line in lines:
            txt = self._clean_text(raw_line)
            if not txt:
                continue
            color = self._get_sentiment_color(txt)
            bullet_para = (
                f'<para alignment="left">'
                f'<font size="17" color="{color.hexval()}">•</font> {txt}'
                f'</para>'
            )
            story.append(Paragraph(bullet_para, self.styles["MarketBulletPoint"]))
        story.append(Spacer(1, 8))

    @_safely_add_section
    def _ending_page(self, story: List[Any]) -> None:
        """
        Appends a branded ending and disclaimer at the very bottom of the PDF.
        """

        story.append(Spacer(1, 12))

        # Branded footer (centered—use “25” instead of “25px”)
        footer_text = (
            '<para alignment="center">'
            '<font size="30" color="#062747">'
            'Dhanarthi - Stock Analysis'
            '</font></para>'
        )
        story.append(Paragraph(footer_text, self.styles["MarketBodyText"]))
        story.append(Spacer(1, 12))

        # Disclaimer (centered, smaller—using body_size-1)
        disclaimer = self._get_text("disclaimer")
        disc_para = (
            f'<para alignment="center">'
            f'<font size="{self.body_size - 1}" color="#062747">'
            f'{disclaimer}'
            f'</font></para>'
        )
        story.append(Paragraph(disc_para, self.styles["MarketBodyText"]))


    def generate(self, output_path: str) -> None:
        """
        Builds the PDF file at the given output path. All sections are executed in order,
        and any errors in one section will be logged without aborting the rest.
        """
        doc = SimpleDocTemplate(
            output_path,
            pagesize=letter,
            leftMargin=36,
            rightMargin=36,
            topMargin=36,
            bottomMargin=36,
        )

        story: List[Any] = []

        # Title + Legend
        self._add_title(story)
        self._add_color_legend(story)

        # In‐order sections
        for section_method in [
            self._add_predictions,
            self._add_market_analysis,
            self._add_market_overview,
            self._add_sector_movement,
            self._add_top_performers,
            self._add_news_highlights,
            self._add_technical_snapshot,
            self._add_institutional_activity,
            self._add_financial_indicators,
            self._add_summary,
        ]:
            section_method(story)
            story.append(Spacer(1, 12))

        # Ending + Disclaimer
        self._ending_page(story)

        try:
            doc.build(story)
            logger.info("Successfully built PDF: %s", output_path)
        except Exception as e:
            logger.error("Failed to build PDF (%s): %s", output_path, e)


