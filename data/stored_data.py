import asyncio
import json
import logging
import os
import shutil
from datetime import datetime, timedelta

from fastapi.responses import JSONResponse
from nsepython import nse_holidays
from database.database import supabase
from deep_translator import GoogleTranslator

# Configure logging
logger = logging.getLogger("stored_data")

def get_last_nse_trading_day():
    """
    Find the most recent NSE trading day.
    
    Returns:
        str: ISO format date string of the last trading day
    """
    logger.debug("Calculating last NSE trading day")
    today = datetime.now().date()
    
    try:
        holidays = [datetime.strptime(h['tradingDate'], "%d-%b-%Y").date()
                   for h in nse_holidays()['CM']]
        logger.debug(f"Successfully retrieved {len(holidays)} NSE holidays")
    except Exception as e:
        logger.warning(f"Failed to retrieve NSE holidays: {str(e)}")
        logger.warning("Using weekends-only holiday calculation")
        holidays = []
    
    # Start from yesterday and go back until you find a valid trading day
    offset = 1
    max_days_to_check = 10  # Safety limit
    
    while offset < max_days_to_check:
        candidate = today - timedelta(days=offset)
        # Trading days are weekdays (0-4 are Monday to Friday) that aren't holidays
        if candidate.weekday() < 5 and candidate not in holidays:
            logger.info(f"Last trading day determined to be: {candidate.isoformat()}")
            return candidate.isoformat()
        offset += 1
    
    # Fallback if no valid day found within limit
    logger.warning(f"No valid trading day found within {max_days_to_check} days, using yesterday")
    yesterday = (today - timedelta(days=1)).isoformat()
    return yesterday

async def fetch_market_data(date):
    """
    Fetch market data for a specific date from the database.
    
    Args:
        date (str): ISO format date string
        
    Returns:
        list: List of market data records
    """
    logger.info(f"Fetching market data for date: {date}")
    try:
        response = await asyncio.to_thread(
            lambda: supabase.table("daily_market_data")
            .select("*")
            .eq("date", date)
            .execute()
        )
        
        logger.info(f"Database query complete, retrieved {len(response.data) if response.data else 0} records")
        return response.data
    except Exception as e:
        logger.error(f"Error fetching market data from database: {str(e)}", exc_info=True)
        raise RuntimeError(f"Database query failed: {str(e)}")

def create_pdf_path(prefix="report"):
    """
    Create a path for saving the PDF report.
    
    Args:
        prefix (str): Prefix for the filename
        
    Returns:
        tuple: (output_dir, pdf_filename, pdf_path)
    """
    output_dir = os.getenv("MARKET_PDF_DIR", "./reports")
    os.makedirs(output_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    pdf_filename = f"Stock_Market_{timestamp}.pdf"
    pdf_path = os.path.join(output_dir, pdf_filename)
    
    logger.debug(f"Created PDF path: {pdf_path}")
    return output_dir, pdf_filename, pdf_path

def create_cleanup_task(pdf_path, temp_dir):
    """
    Create a cleanup function for temporary files.
    
    Args:
        pdf_path (str): Path to the PDF file
        temp_dir (str): Path to the temporary directory
        
    Returns:
        function: Cleanup function
    """
    def cleanup():
        logger.debug(f"Running cleanup task for {pdf_path} and {temp_dir}")
        try:
            if os.path.exists(pdf_path):
                os.remove(pdf_path)
                logger.debug(f"Removed temporary PDF file: {pdf_path}")
            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir, ignore_errors=True)
                logger.debug(f"Removed temporary directory: {temp_dir}")
        except Exception as e:
            logger.error(f"Error cleaning up temporary files: {str(e)}")

    return cleanup

def extract_text_from_json(value):
    """
    Safely extract text from JSON string or dictionary.
    
    Args:
        value: Value to extract text from (string, dict, or other)
        
    Returns:
        str: Extracted text content
    """
    if value is None:
        return ""
        
    if isinstance(value, str):
        try:
            # Check if it's a JSON string
            parsed = json.loads(value)
            if isinstance(parsed, dict):
                for key in parsed:
                    if isinstance(parsed[key], str):
                        return parsed[key]
            return value  # Return original if no extraction pattern matched
        except json.JSONDecodeError:
            # Handle potential invalid JSON
            logger.debug("Failed to parse as JSON, returning original string")
            return value  # Not a JSON string, return as is
    elif isinstance(value, dict):
        # If it's already a dict, check for known patterns
        for key in value:
            if isinstance(value[key], str):
                return value[key]
        return json.dumps(value)  # Fallback - convert dict to string
    else:
        return str(value)

# def transform_market_data(original_data):
#     """
#     Transform database data into the format required by the PDF generator.
    
#     Args:
#         original_data (dict): Raw market data from database
        
#     Returns:
#         dict: Transformed data structure for PDF generator
#     """
#     logger.info("Transforming market data for PDF generation")
    
#     try:
#         # Process market analysis
#         market_analysis_raw = original_data.get("market_analysis", {})
#         market_analysis = extract_text_from_json(market_analysis_raw)
        
#         # Process market overview
#         market_overview_data = original_data.get("market_overview", {}).get("market_overview", {})
#         indices = market_overview_data.get("indices", [])
#         market_overview_insights = market_overview_data.get("insights", "")
        
#         # Process sector movement - ensure change_percentage exists
#         sector_movement_data = original_data.get("sector_movement", {}).get("sector_movement", {})
#         sectors_list = sector_movement_data.get("data", [])
#         # Ensure each sector has change_percentage field
#         for sector in sectors_list:
#             if "change_percentage" not in sector:
#                 sector["change_percentage"] = 0.0
#         sector_movement_insights = sector_movement_data.get("insight", "")
        
#         # Process top performers
#         top_performers_data = original_data.get("top_performers", {}).get("top_performers", {})
#         top_gainers = top_performers_data.get("top_gainers", [])
#         top_losers = top_performers_data.get("top_losers", [])
#         top_performers_insights = top_performers_data.get("insight", "")
        
#         # Process news data
#         news_data = original_data.get("news_data", {}).get("news_data", {})
#         news_impact = news_data.get("news_impact", [])
#         india_news = news_data.get("india_news", [])
#         global_news = news_data.get("global_news", [])
#         news_timestamp = news_data.get("timestamp", "")
#         news_status = news_data.get("status", "")
        
#         # Process technical data
#         technical_data = original_data.get("technical_data", {}).get("technical_data", {})
#         technical_date = technical_data.get("date", "")
#         technical_snapshot = technical_data.get("snapshot", {})
#         technical_insights = technical_data.get("insights", [])
        
#         # Process institutional activity
#         institutional_data = original_data.get("institutional_activity", {}).get("institutional_activity", {})
#         institutional_data_values = institutional_data.get("data", {})
#         institutional_insights = institutional_data.get("insight", "")
        
#         # Process financial indicators
#         financial_indicators = original_data.get("financial_indicators", {}).get("financial_indicators", {})
        
#         # Process market summary
#         market_summary_raw = original_data.get("market_summary", {})
#         market_summary = extract_text_from_json(market_summary_raw)
        
#         # Process market predictions
#         market_prediction_raw = original_data.get("market_prediction", {})
#         market_predictions = extract_text_from_json(market_prediction_raw)
        
#         # Log the processed values for debugging (truncated to avoid massive logs)
#         logger.debug(f"Processed market_analysis: {market_analysis[:100]}...")
#         logger.debug(f"Processed market_summary: {market_summary[:100]}...")
#         logger.debug(f"Processed market_predictions: {market_predictions[:100]}...")
        
#         # Create the transformed data structure
#         transformed_data = {
#             "market_analysis": market_analysis,
#             "market_overview": {
#                 "indices": indices,
#                 "insights": market_overview_insights
#             },
#             "sector_movement": {
#                 "data": sectors_list,
#                 "insights": sector_movement_insights
#             },
#             "top_performers": {
#                 "top_gainers": top_gainers,
#                 "top_losers": top_losers,
#                 "insights": top_performers_insights
#             },
#             "news_highlights": {
#                 "news_impact": news_impact,
#                 "india_news": india_news,
#                 "global_news": global_news,
#                 "timestamp": news_timestamp,
#                 "status": news_status
#             },
#             "technical_snapshot": {
#                 "date": technical_date,
#                 "snapshot": technical_snapshot,
#                 "insights": technical_insights
#             },
#             "institutional_activity": {
#                 "data": institutional_data_values,
#                 "insights": institutional_insights
#             },
#             "financial_indicators": financial_indicators,
#             "market_summary": market_summary,
#             "market_predictions": market_predictions
#         }
        
#         # Validate the transformed data structure contains all required sections
#         required_keys = [
#             "market_analysis", "market_overview", "sector_movement", 
#             "top_performers", "news_highlights", "technical_snapshot",
#             "institutional_activity", "financial_indicators", 
#             "market_summary", "market_predictions"
#         ]
        
#         missing_keys = [key for key in required_keys if key not in transformed_data]
#         if missing_keys:
#             logger.error(f"Missing required data sections: {missing_keys}")
#             raise ValueError(f"Market data is missing required sections: {missing_keys}")
            
#         logger.info("Market data transformation completed successfully")
#         return transformed_data
        
#     except Exception as e:
#         logger.error(f"Error transforming market data: {str(e)}", exc_info=True)
#         raise RuntimeError(f"Failed to transform market data: {str(e)}")

def _sync_get_latest_data():
    return (
        supabase
        .from_("daily_market_data")     
        .select("*")
        .order("date", desc=True)
        .limit(1)
        .execute()
    )

async def get_latest_data():
    return await asyncio.to_thread(_sync_get_latest_data)

def transform_market_data():
    print("[API] Fetching latest report from Supabase DB")
    result =  get_latest_data() 
    records = result.data if result and hasattr(result, "data") else []

    if not records:
        return JSONResponse({"error": "Market data not available in DB."}, status_code=503)

    record = records[0]
    print(f"[API] Fetched latest record from DB for date {record.get('date')}")

    response = {}

    if "market_overview" in record:
        mo = record["market_overview"]
        for k in ["date", "timestamp", "market_overview", "insights", "format"]:
            if k in mo:
                response[k] = mo[k]

    for key in [
        "sector_movement",
        "institutional_activity",
        "top_performers",
        "technical_data",
        "financial_indicators",
        "news_data",
        "market_analysis",
        "market_summary",
        "market_prediction",
    ]:
        if key in record:
            response[key] = record[key]

    return JSONResponse(content=response)

def translate_text_safe(text, target_lang):
    """
    Translate a single string to target language, with error handling.
    """
    try:
        if not isinstance(text, str) or not text.strip():
            return text
            
        if target_lang.lower() == 'english':
            return text
            
        return GoogleTranslator(source='en', target=target_lang.lower()).translate(text)
    except Exception as e:
        logger.warning(f"Translation failed for '{str(text)[:50]}...': {e}")
        return text

def translate_list_of_dicts(data_list, fields, target_lang):
    """
    Translate specified fields in a list of dictionaries.
    """
    if target_lang.lower() == 'english':
        return data_list
        
    translated = []
    for item in data_list:
        if not isinstance(item, dict):
            translated.append(item)
            continue
        translated_item = item.copy()
        for field in fields:
            if field in item and isinstance(item[field], str):
                translated_item[field] = translate_text_safe(item[field], target_lang)
        translated.append(translated_item)
    return translated

def translate_market_data(data: dict, target_lang: str = 'hindi') -> dict:
    """
    Translate structured market data dictionary to target language.
    
    Args:
        data (dict): Market data to translate
        target_lang (str): Target language ('hindi' or 'english')
        
    Returns:
        dict: Translated market data
    """
    try:
        logger.info(f"Starting translation to {target_lang}")
        
        if target_lang.lower() not in ['hindi', 'english']:
            raise ValueError("Invalid target language. Supported options: 'hindi' or 'english'")

        # Skip translation if English is requested
        if target_lang.lower() == 'english':
            return data

        # Market analysis
        data["market_analysis"] = translate_text_safe(data.get("market_analysis", ""), target_lang)

        # Market overview
        overview = data.get("market_overview", {})
        overview["insights"] = translate_text_safe(overview.get("insights", ""), target_lang)
        overview["indices"] = translate_list_of_dicts(
            overview.get("indices", []), 
            ["name"], 
            target_lang
        )
        data["market_overview"] = overview

        # Sector movement
        sector = data.get("sector_movement", {})
        sector["insights"] = translate_text_safe(sector.get("insights", ""), target_lang)
        sector["data"] = [
            {
                **s,
                "name": translate_text_safe(s.get("name", ""), target_lang),
                "change_percentage": s.get("change_percentage", 0.0)
            } for s in sector.get("data", [])
        ]
        data["sector_movement"] = sector

        # Top performers
        top = data.get("top_performers", {})
        top["insights"] = translate_text_safe(top.get("insights", ""), target_lang)
        top["top_gainers"] = translate_list_of_dicts(
            top.get("top_gainers", []), 
            ["name", "sector"], 
            target_lang
        )
        top["top_losers"] = translate_list_of_dicts(
            top.get("top_losers", []), 
            ["name", "sector"], 
            target_lang
        )
        data["top_performers"] = top

        # News highlights
        news = data.get("news_highlights", {})
        news["news_impact"] = translate_list_of_dicts(
            news.get("news_impact", []), 
            ["headline", "summary"], 
            target_lang
        )
        news["india_news"] = translate_list_of_dicts(
            news.get("india_news", []), 
            ["headline", "summary"], 
            target_lang
        )
        news["global_news"] = translate_list_of_dicts(
            news.get("global_news", []), 
            ["headline", "summary"], 
            target_lang
        )
        data["news_highlights"] = news

        # Technical snapshot
        technical = data.get("technical_data", {})
        translated_insights = []
        for insight in technical.get("insights", []):
            if isinstance(insight, str):
                translated_insights.append(translate_text_safe(insight, target_lang))
            elif isinstance(insight, dict) and "text" in insight:
                translated = insight.copy()
                translated["text"] = translate_text_safe(insight["text"], target_lang)
                translated_insights.append(translated)
            else:
                translated_insights.append(insight)
        technical["insights"] = translated_insights

        # Translate category names and index names in snapshot
        snapshot = technical.get("snapshot", {})
        translated_snapshot = {}
        for category, indices in snapshot.items():
            translated_category = translate_text_safe(category, target_lang)
            translated_snapshot[translated_category] = {}
            for index_name, values in indices.items():
                translated_index = translate_text_safe(index_name, target_lang)
                translated_snapshot[translated_category][translated_index] = values
        technical["snapshot"] = translated_snapshot
        data["technical_snapshot"] = technical

        # Institutional activity
        institution = data.get("institutional_activity", {})
        institution["insights"] = translate_text_safe(institution.get("insights", ""), target_lang)
        data["institutional_activity"] = institution

        # Market summary & predictions
        data["market_summary"] = translate_text_safe(data.get("market_summary", ""), target_lang)
        data["market_predictions"] = translate_text_safe(data.get("market_predictions", ""), target_lang)

        logger.info(f"Translation to {target_lang} completed successfully")
        return data

    except Exception as e:
        logger.exception(f"Failed to translate market data to {target_lang}")
        raise RuntimeError(f"Translation to {target_lang} failed")