import logging
import os
import json
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from pdf_generator.comprehensive_market import ComprehensiveMarketPDFGenerator
from data.stored_data import (
    get_last_nse_trading_day,
    create_pdf_path,
    create_cleanup_task,
    get_latest_data,
    transform_market_data,
    fetch_market_data,
)
from datetime import datetime
import tempfile
import google.generativeai as genai
from typing import Dict, Any, Tuple, List, Union
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("pdf_api")
file_handler = logging.FileHandler("market_api.log")
file_handler.setFormatter(logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s"))
logger.addHandler(file_handler)

# FastAPI router
router = APIRouter(
    prefix="/api/pdf",
    tags=["DB PDF Generation Endpoints"],
    responses={404: {"description": "Not found"}},
)

# Helper functions
def split_dict_into_chunks(data: Dict[str, Any], chunk_size: int = 5) -> List[Dict[str, Any]]:
    """Split a dict into smaller dict chunks by keys."""
    keys = list(data.keys())
    chunks = [dict(list(data.items())[i:i + chunk_size]) for i in range(0, len(keys), chunk_size)]
    return chunks

def merge_translated_chunks(chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Merge translated JSON chunks into one dict."""
    merged = {}
    for chunk in chunks:
        merged.update(chunk)
    return merged

def log_pdf_generation_success(endpoint_name: str, pdf_path: str) -> None:
    """Log success for PDF generation."""
    logger.info(f"Successfully generated PDF for {endpoint_name}: {pdf_path}")

def log_pdf_generation_error(endpoint_name: str, error: Exception) -> None:
    """Log error for PDF generation."""
    logger.error(f"Error generating PDF for {endpoint_name}: {str(error)}", exc_info=True)

def create_temp_pdf_path(lang, prefix="report"):
    """Create a temporary path for storing the PDF file."""
    logger.debug(f"Creating PDF path for {prefix} in market_pdfs directory")
    market_pdfs_dir = os.path.join(os.getcwd(), "market_pdfs")
    os.makedirs(market_pdfs_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y_%m_%d")
    pdf_filename = f"Stock_Market_{timestamp}_{lang}.pdf"
    pdf_path = os.path.join(market_pdfs_dir, pdf_filename)
    logger.debug(f"Created PDF path: {pdf_path}")
    return market_pdfs_dir, pdf_filename, pdf_path

def clean_json_response(response_text: str) -> str:
    """Clean up the raw translation response and ensure it's valid JSON."""
    # Strip leading/trailing whitespace and newlines
    response_text = response_text.strip()
    
    # Remove unnecessary escaped characters and clean up code block wrappers
    response_text = response_text.replace(r'\n', ' ').replace(r'\r', '')
    if response_text.startswith("```json"):
        response_text = response_text[7:]
    elif response_text.startswith("```"):
        response_text = response_text[3:]
    if response_text.endswith("```"):
        response_text = response_text[:-3]
    
    if response_text.startswith("'") and response_text.endswith("'"):
        response_text = response_text[1:-1]
    
    try:
        first_brace = response_text.index('{')
        last_brace = response_text.rindex('}') + 1
        response_text = response_text[first_brace:last_brace]
    except ValueError:
        logger.error(f"Unable to clean the JSON response: {response_text}")
        return ""
    
    return response_text.strip()

def validate_json(json_str: str) -> Tuple[bool, str]:
    """Validate if the given string is a valid JSON."""
    try:
        json.loads(json_str)
        return True, ""
    except json.JSONDecodeError as e:
        return False, f"Error at line {e.lineno}, column {e.colno}: {e.msg}"

# Translation functions (modify these based on your needs)
async def translate_to_hindi(data: Dict[str, Any]) -> Dict[str, Any]:
    """Translate content from English to Hindi using Gemini model."""
    hindi_prompt = f"""
        You are a professional financial content translator for Hindi-language media in India.
        Please translate the following JSON content from English to Hindi.
        Maintain the exact same JSON structure and formatting.
        Here is the JSON to translate:
        {json.dumps(data, ensure_ascii=False, indent=2)}
    """
    try:
        model = genai.GenerativeModel("gemini-2.0-flash-exp")
        response = model.generate_content(hindi_prompt)
        response_text = response.text
        logger.debug(f"Raw Gemini response: {response_text}")
        cleaned_response = clean_json_response(response_text)
        is_valid, error_msg = validate_json(cleaned_response)
        if not is_valid:
            logger.error(f"Invalid JSON from Gemini: {error_msg}")
            return data  # return original chunk if invalid
        return json.loads(cleaned_response)
    except Exception as e:
        logger.error(f"Error in translation: {str(e)}", exc_info=True)
        return data

# Fetching and transforming market data
async def json_data():
    result = await get_latest_data()  
    records = result.data if result and hasattr(result, "data") else []
    if not records:
        return JSONResponse({"error": "Market data not available in DB."}, status_code=503)
    record = records[0]
    logger.info(f"Fetched latest record from DB for date {record.get('date')}")
    
    response = {}

    # Process market overview
    if "market_overview" in record:
        mo = record["market_overview"]
        indices_list = []
        if isinstance(mo.get("market_overview", {}), dict):
            for item in mo["market_overview"]["indices"]:
                indices_list.append({
                    "name": item["name"],
                    "ltp": str(item.get("ltp", 0)),
                    "day_change": str(item.get("day_change", 0)),
                    "day_change_percent": str(item.get("day_change_percent", 0)),
                    "num_companies": item.get("num_companies", "N/A")
                })
        response["market_overview"] = {
            "indices": indices_list,
            "insights": mo.get("market_overview", {}).get("insights", "")
        }
    
    # Extract sector movement and insights data
    if "sector_movement" in record:
        sm = record["sector_movement"]
        sector_data = []
        for sector in sm.get("sector_movement", {}).get("data", []):
            sector_data.append({
                "sector_name": sector.get("sector_name", ""),
                "advances": sector.get("advances", 0),
                "declines": sector.get("declines", 0),
                "adv_decl_ratio": sector.get("adv_decl_ratio", 0),
                "day_change_pct": sector.get("day_change_pct", 0),
                "qtr_change_pct": sector.get("qtr_change_pct", 0),
                "week_change_pct": sector.get("week_change_pct", 0),
                "month_change_pct": sector.get("month_change_pct", 0),
                "dividend_yield": sector.get("dividend_yield", 0)
            })
        response["sector_movement"] = {
            "data": sector_data,
            "insight": sm.get("sector_movement", {}).get("insight", [])
        }

    # Institutional activity insights
    if "institutional_activity" in record:
        ia = record["institutional_activity"]
        response["institutional_activity"] = {
            "data": {
                "fii": ia.get('institutional_activity',{}).get('fii',{}),
                "dii": ia.get('institutional_activity',{}).get('dii',{})
            },
            "insight": ia.get('insights', "")
        }

    # Add other market data (top performers, technical data, etc.)
    if "top_performers" in record:
        tp = record["top_performers"]
        response["top_performers"] = {
            "top_gainers": tp.get("top_gainers", []),
            "top_losers": tp.get("top_losers", []),
            "insight": tp.get("insight", "")
        }

    if "technical_data" in record:
        response["technical_data"] = record["technical_data"]
    if "financial_indicators" in record:
        fi = record["financial_indicators"]
        response["financial_indicators"] = {
            "financial_indicators": fi.get("financial_indicators", {}),
            "_insights": {
                "value": fi.get("financial_indicators", {}).get("_insights", {}).get("value", []).splitlines()
            }
        }
        print(response["financial_indicators"])
    if "news_data" in record:
        response["news_data"] = record["news_data"]
    if "market_analysis" in record:
        response["market_analysis"] = record["market_analysis"]
    if "market_summary" in record:
        response["market_summary"] = record["market_summary"]
    if "market_prediction" in record:
        response["market_prediction"] = record["market_prediction"]
    
    return response

# PDF generation
async def generate_and_return_market_pdfs(language: str = "both"):
    transformed_data = await json_data()
    pdf_paths = []
    langs = ["english", "hindi"] if language.lower() == "both" else [language.lower()]
    
    for lang in langs:
        data = transformed_data
        if lang == "hindi":
            try:
                data = await translate_to_hindi(transformed_data)
            except Exception as e:
                logger.error(f"Fallback to English due to translation error: {e}")
                data = transformed_data  # fallback to English if translation fails
                
        temp_dir, pdf_filename, pdf_path = create_temp_pdf_path(
            lang=lang,
            prefix="comprehensive_market_analysis"
        )
        ComprehensiveMarketPDFGenerator(data, lang=lang).generate(pdf_path)
        if os.path.exists(pdf_path):
            log_pdf_generation_success(f"comprehensive-market-analysis-{lang}", pdf_path)
            pdf_paths.append((pdf_path, pdf_filename, temp_dir))
    
    return pdf_paths

# API Endpoint for PDF generation
@router.get("/latest-market-data", response_class=FileResponse)
async def transform_market_data(background_tasks: BackgroundTasks, language: str = "both"):
    try:
        pdf_paths = await generate_and_return_market_pdfs(language)
        if not pdf_paths:
            raise HTTPException(500, "Failed to generate any PDF reports")
        if os.getenv("ENABLE_PDF_CLEANUP", "false").lower() == "true":
            for path, _, temp_dir in pdf_paths:
                background_tasks.add_task(create_cleanup_task, path, temp_dir)
        return FileResponse(
            path=pdf_paths[0][0],
            filename=pdf_paths[0][1],
            media_type="application/pdf"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        raise HTTPException(500, "Internal server error")
