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
def split_dict_into_chunks(data: Dict[str, Any], chunk_size: int = 1) -> List[Dict[str, Any]]:
    """Split a large JSON dictionary into smaller chunks."""
    keys = list(data.keys())
    chunks = []
    for i in range(0, len(keys), chunk_size):
        chunk_keys = keys[i:i + chunk_size]
        chunk = {key: data[key] for key in chunk_keys}
        chunks.append(chunk)
    return chunks

def merge_translated_chunks(chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Merge translated JSON chunks back into a single dictionary."""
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

    # Split the data into smaller chunks if it's Hindi
    chunks = split_dict_into_chunks(data)
    translated_chunks = []
    
    for chunk in chunks:
        # print("chunk: ",chunk)
        hindi_prompt = f"""
            You are a professional financial content translator for Hindi-language media in India.
            Please translate the following JSON content from English to Hindi, following these strict rules:
                - Do NOT translate company names.
                - Do NOT translate stock market-related keywords (e.g., share, dividend, stock, IPO, NSE, BSE, equity, market, etc.).
                - Do NOT translate English words that are commonly understood and easily pronounceable in Hindi.
                - Maintain the exact same JSON structure and formatting — do NOT change keys, nesting, or any syntax elements.
                - Only translate the relevant text values from English to Hindi.
                - Focus on clarity, flow, and professional tone.
                - Do NOT add any instruction, comments, explanations, or additional information.
                - Keep all numbers, dates, and special characters exactly as they are.
                - Do NOT modify any JSON keys or structure.
            Here is the JSON to translate:
            {json.dumps(chunk, ensure_ascii=False, indent=2)}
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
                translated_chunks.append(chunk)  # Append original chunk if translation fails
            else:
                translated_chunks.append(json.loads(cleaned_response))  # Append the translated chunk
        except Exception as e:
            logger.error(f"Error in translation: {str(e)}", exc_info=True)
            translated_chunks.append(chunk)  # Fallback to original chunk in case of error

    # Merge all the translated chunks back into one dictionary
    translated_data = merge_translated_chunks(translated_chunks)
    return translated_data

async def json_data():
    result = await get_latest_data()
    records = result.data if result and hasattr(result, "data") else []
    if not records:
        return JSONResponse({"error": "Market data not available in DB."}, status_code=503)
    record = records[0]
    logger.info(f"Fetched latest record from DB for date {record.get('date')}")

    response = {}

    if "market_overview" in record:
        mo = record["market_overview"]
        indices_list = []
        if isinstance(mo.get("market_overview", {}), dict) and "indices" in mo["market_overview"]:
            indices_data = mo["market_overview"]["indices"]
            for symbol, data in indices_data.items():
                if symbol != "_meta":  
                    indices_list.append({
                        "name": symbol,
                        "ltp": str(data.get("Close", 0)),
                        "day_change": str(data.get("Change", 0)),
                        "day_change_percent": str(data.get("Change%", 0)),
                        "open": str(data.get("Open", 0)),
                        "high": str(data.get("High", 0)),
                        "low": str(data.get("Low", 0)),
                        "prev_close": str(data.get("PrevClose", 0))
                    })

        response["market_overview"] = {
            "indices": indices_list,
            "insights": mo.get("market_overview", {}).get("insights", "")
        }

    if "sector_movement" in record:
            sm = record["sector_movement"]
            sector_data = []
            if "sector_movement" in sm and "data" in sm["sector_movement"]:
                for sector in sm["sector_movement"]["data"]:
                    sector_data.append({
                        "sector_name": sector.get("sector_name", ""),
                        "advances": sector.get("advances", 0),
                        "declines": sector.get("declines", 0),
                        "num_companies": sector.get("num_companies", 0),
                        "adv_decl_ratio": sector.get("adv_decl_ratio", 0),
                        "day_change_pct": sector.get("day_change_pct", 0),
                        "qtr_change_pct": sector.get("qtr_change_pct", 0),
                        "week_change_pct": sector.get("week_change_pct", 0),
                        "month_change_pct": sector.get("month_change_pct", 0),
                        "dividend_yield": sector.get("dividend_yield", 0),
                        "roa_annual": sector.get("roa_annual", 0),
                        "roe_annual": sector.get("roe_annual", 0),
                        "source": sector.get("source", "")
                    })
            
            response["sector_movement"] = {
                "data": sector_data,
                "insight": sm.get("sector_movement", {}).get("insight", "")
            }

    if "institutional_activity" in record:
        ia = record["institutional_activity"]
        institutional_data = {}
        
        if "institutional_activity" in ia:
            inst_activity = ia["institutional_activity"]
            institutional_data = {
                "fii": {
                    "buy_value": inst_activity.get("fii", {}).get("buy_value", 0),
                    "sell_value": inst_activity.get("fii", {}).get("sell_value", 0),
                    "net_value": inst_activity.get("fii", {}).get("net_value", 0)
                },
                "dii": {
                    "buy_value": inst_activity.get("dii", {}).get("buy_value", 0),
                    "sell_value": inst_activity.get("dii", {}).get("sell_value", 0),
                    "net_value": inst_activity.get("dii", {}).get("net_value", 0)
                },
                "source": inst_activity.get("source", "")
            }
        
        response["institutional_activity"] = {
            "data": institutional_data,
            "insights": ia.get("insights", "")
        }

    if "top_performers" in record:
        tp = record["top_performers"]
        response["top_performers"] = {
            "top_gainers": tp.get("top_gainers", []),
            "top_losers": tp.get("top_losers", []),
            "insight": tp.get("insight", "")
        }

    if "technical_data" in record:
        td = record["technical_data"]
        response["technical_data"] = {
            "date": td.get("technical_data", {}).get("date", ""),
            "insights": td.get("technical_data", {}).get("insights", []),
            "snapshot": td.get("technical_data", {}).get("snapshot", {})
        }

    if "financial_indicators" in record:
        fi = record["financial_indicators"]
        financial_data = fi.get("financial_indicators", {})
        
        insights_data = financial_data.get("_insights", {})
        insights_list = []
        if isinstance(insights_data.get("value", ""), str):
            insights_list = insights_data["value"].split('\n')
        
        response["financial_indicators"] = {
            "data": {k: v for k, v in financial_data.items() if k != "_insights"},
            "insights": insights_list
        }

    if "news_data" in record:
        nd = record["news_data"]
        response["news_data"] = {
            "status": nd.get("news_data", {}).get("status", ""),
            "timestamp": nd.get("news_data", {}).get("timestamp", ""),
            "india_news": nd.get("news_data", {}).get("india_news", []),
            "global_news": nd.get("news_data", {}).get("global_news", []),
            "news_impact": nd.get("news_data", {}).get("news_impact", [])
        }

    if "market_analysis" in record:
        response["market_analysis"] = record["market_analysis"]

    if "market_summary" in record:
        response["market_summary"] = record["market_summary"]

    if "market_prediction" in record:
        response["market_prediction"] = record["market_prediction"]
    
    if "data_period" in record:
        response["data_period"] = record["data_period"]
    
    response["metadata"] = {
        "id": record.get("id", ""),
        "date": record.get("date", ""),
        "last_updated": record.get("last_updated", "")
    }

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