import json
from typing import Any, Dict, List, Union
import asyncio
import logging
from fastapi import HTTPException

# Initialize logger
logger = logging.getLogger("translation_service")

# You can use any translation service here - Google Translate, Azure Translator, etc.
# This is a placeholder - replace with actual translation implementation
async def translate_text(text: str, source_lang: str = "en", target_lang: str = "hi") -> str:
    """
    Translate text from source language to target language.
    Placeholder function - implement with your preferred translation service.
    """
    try:
        # IMPLEMENTATION OPTIONS:
        # 1. Google Translate API
        # from google.cloud import translate_v2 as translate
        # translate_client = translate.Client()
        # result = translate_client.translate(text, target_language=target_lang)
        # return result["translatedText"]
        
        # 2. Azure Translator
        # import requests, uuid
        # key = "YOUR_AZURE_KEY"
        # endpoint = "https://api.cognitive.microsofttranslator.com"
        # location = "YOUR_RESOURCE_LOCATION"
        # path = '/translate'
        # constructed_url = endpoint + path
        # params = {'api-version': '3.0', 'from': source_lang, 'to': target_lang}
        # headers = {
        #     'Ocp-Apim-Subscription-Key': key,
        #     'Ocp-Apim-Subscription-Region': location,
        #     'Content-type': 'application/json',
        #     'X-ClientTraceId': str(uuid.uuid4())
        # }
        # body = [{'text': text}]
        # response = requests.post(constructed_url, params=params, headers=headers, json=body)
        # result = response.json()
        # return result[0]["translations"][0]["text"]
        
        # For demonstration, we're using a placeholder
        # In production, replace with actual API call
        if not text or not isinstance(text, str):
            return text
            
        # This is just for demonstration - replace with actual API call
        # Simple word replacements to demonstrate the concept
        hindi_words = {
            "market": "बाजार",
            "analysis": "विश्लेषण",
            "overview": "अवलोकन",
            "insights": "अंतर्दृष्टि",
            "sector": "क्षेत्र",
            "movement": "गतिविधि",
            "performers": "प्रदर्शनकर्ता",
            "gainers": "बढ़त",
            "losers": "गिरावट",
            "news": "समाचार",
            "highlights": "मुख्य बातें",
            "global": "वैश्विक",
            "technical": "तकनीकी",
            "snapshot": "स्नैपशॉट",
            "institutional": "संस्थागत",
            "activity": "गतिविधि",
            "financial": "वित्तीय",
            "indicators": "संकेतक",
            "summary": "सारांश",
            "predictions": "भविष्यवाणी",
            "the": "द",
            "and": "और",
            "in": "में",
            "of": "का",
            "is": "है",
            "to": "को",
            "for": "के लिए"
        }
        
        # Preserve technical terms by adding space between them
        for term in hindi_words:
            # Replace only whole words with spaces around them
            text = text.replace(f" {term} ", f" {hindi_words[term]} ")
            # Handle start of string
            text = text.replace(f"{term} ", f"{hindi_words[term]} ")
            # Handle end of string
            text = text.replace(f" {term}", f" {hindi_words[term]}")
            # Handle entire string is just the term
            if text == term:
                text = hindi_words[term]
                
        return text
        
    except Exception as e:
        logger.error(f"Translation error: {str(e)}")
        # Return original text if translation fails
        return text


# Define technical terms that should remain in English
# Extend this list with domain-specific terms
PRESERVE_TERMS = [
    "NSE", "BSE", "NIFTY", "SENSEX", "FII", "DII", "GDP", "CPI", "IIP", 
    "RBI", "SEBI", "USD", "INR", "RSI", "MACD", "EMA", "SMA", "P/E", "EPS"
]


async def translate_value(value: Any, source_lang: str = "en", target_lang: str = "hi") -> Any:
    """
    Translate a single value, handling different data types appropriately.
    """
    if value is None:
        return None
    elif isinstance(value, bool):
        return value
    elif isinstance(value, (int, float)):
        return value
    elif isinstance(value, str):
        # Skip translation for numeric strings, empty strings, or technical terms
        if not value or value.strip() == "" or value.isdigit() or value in PRESERVE_TERMS:
            return value
            
        # Check if the value is a JSON string
        try:
            json_obj = json.loads(value)
            # If it's a valid JSON, translate its content recursively
            translated_json = await translate_json_object(json_obj, source_lang, target_lang)
            return json.dumps(translated_json, ensure_ascii=False)
        except (json.JSONDecodeError, TypeError):
            # Not a JSON string, translate as plain text
            return await translate_text(value, source_lang, target_lang)
    elif isinstance(value, dict):
        return await translate_json_object(value, source_lang, target_lang)
    elif isinstance(value, list):
        return await translate_json_array(value, source_lang, target_lang)
    else:
        # For any other type, return as is
        return value


async def translate_json_object(json_obj: Dict[str, Any], source_lang: str = "en", target_lang: str = "hi") -> Dict[str, Any]:
    """
    Recursively translate a JSON object while preserving its structure.
    """
    if not isinstance(json_obj, dict):
        return json_obj
        
    result = {}
    # Process each key-value pair
    for key, value in json_obj.items():
        # Keep keys as they are (don't translate keys)
        result[key] = await translate_value(value, source_lang, target_lang)
    
    return result


async def translate_json_array(json_array: List[Any], source_lang: str = "en", target_lang: str = "hi") -> List[Any]:
    """
    Recursively translate each item in a JSON array.
    """
    if not isinstance(json_array, list):
        return json_array
        
    result = []
    # Process each item in the array
    for item in json_array:
        result.append(await translate_value(item, source_lang, target_lang))
    
    return result


async def translate_market_data(data: Dict[str, Any], target_lang: str = "hi") -> Dict[str, Any]:
    """
    Translate the market data JSON to the target language.
    """
    if target_lang.lower() == "en":
        # No translation needed for English
        return data
        
    try:
        logger.info(f"Translating market data to {target_lang}")
        
        # Clone the original data to avoid modifying it
        translated_data = await translate_json_object(data, "en", target_lang)
        
        logger.info(f"Successfully translated market data to {target_lang}")
        return translated_data
        
    except Exception as e:
        logger.error(f"Error translating market data: {str(e)}")
        # Return original data if translation fails
        return data