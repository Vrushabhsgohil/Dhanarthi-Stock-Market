from apscheduler.schedulers.asyncio import AsyncIOScheduler
from routers.stored_data_endpoints import generate_and_return_market_pdfs
from routers.pdf_endpoints import generate_comprehensive_market_pdf
import os
import asyncio
import logging
from datetime import datetime
import pytz
from fastapi import APIRouter, BackgroundTasks
from apscheduler.schedulers.background import BackgroundScheduler
from telegram import Bot
from dotenv import load_dotenv
import glob

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("bot.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Get credentials from environment variables
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
STOCK_CHANNEL_ID = os.getenv("STOCK_CHANNEL_ID")
DHANARTHI_CHANNEL_ID = os.getenv("DHANARTHI_CHANNEL_ID")
TIMEZONE = os.getenv("TIMEZONE", "Asia/Kolkata")  # Default to IST if not specified
PDF_FOLDER = os.getenv("PDF_FOLDER", "market_pdfs")  # Folder containing your PDFs

# Get scheduling time from environment variables (default to 8:30 AM)
SCHEDULE_HOUR = int(os.getenv("SCHEDULE_HOUR", "8"))
SCHEDULE_MINUTE = int(os.getenv("SCHEDULE_MINUTE", "30"))

# Validate required environment variables
if not TELEGRAM_TOKEN or not STOCK_CHANNEL_ID or not DHANARTHI_CHANNEL_ID:
    logger.error("Missing required environment variables. Please check .env file.")
    raise ValueError("TELEGRAM_TOKEN and CHANNEL_ID must be set in environment variables")

# Create router
router = APIRouter(
    prefix="/api/pdf",
    tags=["DB PDF Generation Endpoints"],
    responses={404: {"description": "Not found"}},
)

# Initialize the bot
bot = Bot(token=TELEGRAM_TOKEN)

# Global scheduler variable
scheduler = None

def normalize_pdf_folder():
    global PDF_FOLDER
    logger.info(f"Original PDF_FOLDER value: {PDF_FOLDER}")

    if os.path.isfile(PDF_FOLDER):
        specific_pdf = PDF_FOLDER
        PDF_FOLDER = os.path.dirname(PDF_FOLDER) or "."
        logger.info(f"PDF_FOLDER was a file. Using directory: {PDF_FOLDER}")
        logger.info(f"Specific PDF file: {specific_pdf}")
        return specific_pdf
    else:
        if not os.path.exists(PDF_FOLDER):
            logger.info(f"Creating PDF folder: {PDF_FOLDER}")
            os.makedirs(PDF_FOLDER, exist_ok=True)
        return None

async def send_pdfs_to_both_channels():
    """Send market PDFs to both Stock and Dhanarthi channels."""
    try:
        current_date = datetime.now().strftime("%Y-%m-%d")

        if os.path.isdir(PDF_FOLDER):
            hindi_pdfs = glob.glob(os.path.join(PDF_FOLDER, "*_hindi.pdf"))
            english_pdfs = glob.glob(os.path.join(PDF_FOLDER, "*_english.pdf"))
        else:
            hindi_pdfs = glob.glob("*_hindi.pdf")
            english_pdfs = glob.glob("*_english.pdf")

        hindi_pdf = max(hindi_pdfs, key=os.path.getmtime) if hindi_pdfs else None
        english_pdf = max(english_pdfs, key=os.path.getmtime) if english_pdfs else None

        if not hindi_pdf and not english_pdf:
            error_message = "❌ Error: No market report PDFs available"
            await bot.send_message(chat_id=STOCK_CHANNEL_ID, text=error_message)
            await bot.send_message(chat_id=DHANARTHI_CHANNEL_ID, text=error_message)
            logger.error("No PDFs available to send")
            return False

        hindi_caption = f"📊 Market Report for {current_date} 📈 (हिंदी)"
        english_caption = f"📊 Market Report for {current_date} 📈 (English)"

        if hindi_pdf:
            with open(hindi_pdf, 'rb') as pdf:
                await bot.send_document(chat_id=STOCK_CHANNEL_ID, document=pdf, caption=hindi_caption)
        if english_pdf:
            with open(english_pdf, 'rb') as pdf:
                await bot.send_document(chat_id=STOCK_CHANNEL_ID, document=pdf, caption=english_caption)

        if hindi_pdf:
            with open(hindi_pdf, 'rb') as pdf:
                await bot.send_document(chat_id=DHANARTHI_CHANNEL_ID, document=pdf, caption=hindi_caption)
        if english_pdf:
            with open(english_pdf, 'rb') as pdf:
                await bot.send_document(chat_id=DHANARTHI_CHANNEL_ID, document=pdf, caption=english_caption)

        logger.info("PDFs sent successfully to both channels")
        return True

    except Exception as e:
        logger.error(f"Error sending PDFs to both channels: {e}")
        error_message = f"❌ Error sending market reports: {str(e)}"
        try:
            await bot.send_message(chat_id=STOCK_CHANNEL_ID, text=error_message)
            await bot.send_message(chat_id=DHANARTHI_CHANNEL_ID, text=error_message)
        except Exception as inner_e:
            logger.error(f"Error sending error message: {inner_e}")
        return False

@router.post("/send-to-both-channels", tags=["Send Options"])
async def send_to_both_channels(background_tasks: BackgroundTasks):
    logger.info("Sending PDFs to both channels requested")
    background_tasks.add_task(send_pdfs_to_both_channels)
    return {
        "status": "success",
        "message": "PDFs sending started to both channels",
        "request_time": datetime.now().strftime("%H:%M:%S"),
    }


def init_scheduler():
    global scheduler
    try:
        if scheduler and scheduler.running:
            scheduler.shutdown()

        # switch to AsyncIOScheduler so we can directly schedule coroutines
        scheduler = AsyncIOScheduler(timezone=pytz.timezone(TIMEZONE))

        # existing daily PDF sender
        scheduler.add_job(
            send_pdfs_to_both_channels,
            trigger='cron',
            hour=SCHEDULE_HOUR,
            minute=SCHEDULE_MINUTE,
            id='daily_send_to_both_channels',
            replace_existing=True,
            max_instances=1
        )
        
        # Scheduler for the scrapp pdf
        # scheduler.add_job(
        #     lambda: asyncio.run(generate_comprehensive_market_pdf("english")),
        #     trigger='cron',
        #     hour=22,
        #     minute=3,
        #     id='english_generate_comprehensive_market_pdfs',
        #     replace_existing=True
        # )
        # scheduler.add_job(
        #     lambda: asyncio.run(generate_comprehensive_market_pdf("hindi")),
        #     trigger='cron',
        #     hour=22,
        #     minute=10,
        #     id='hindi_generate_comprehensive_market_pdfs',
        #     replace_existing=True
        # )
        
        # new: schedule market‐data PDF generation, e.g. at 07:30 every day
        scheduler.add_job(
            generate_and_return_market_pdfs,
            trigger='cron',
            hour=8,
            minute=15,
            id='daily_market_data_pdfs',
            replace_existing=True,
            args=["both"],
            max_instances=1
        )

        scheduler.start()
        logger.info(f"Scheduler started. Next send-PDF at {SCHEDULE_HOUR:02d}:{SCHEDULE_MINUTE:02d}, "
                    f"market-data at 07:30 {TIMEZONE}")
    except Exception as e:
        logger.error(f"Error starting scheduler: {e}")


@router.on_event("startup")
async def startup_event():
    logger.info("Starting the application")
    try:
        bot_info = await bot.get_me()
        logger.info(f"Bot connected successfully: @{bot_info.username}")
    except Exception as e:
        logger.error(f"Failed to connect bot to Telegram: {e}")

    normalize_pdf_folder()
    init_scheduler()
    logger.info("Application startup complete")

