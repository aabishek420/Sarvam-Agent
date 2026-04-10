import httpx
import logging
from typing import List
from config import settings

logger = logging.getLogger(__name__)

async def trigger_outbound_call(phone_number: str) -> dict:
    """
    Fire an HTTP POST request to Exotel's REST API to trigger an outbound call.
    """
    if not settings.EXOTEL_API_KEY or not settings.EXOTEL_TOKEN:
        logger.error("Exotel credentials not configured.")
        return {"error": "Exotel credentials not configured"}

    url = f"https://api.exotel.com/v1/Accounts/{settings.EXOTEL_SID}/Calls/connect.json"
    
    # We replace http/https with wss/ws for the websocket URL
    wss_url = settings.PUBLIC_URL.replace("https://", "wss://").replace("http://", "ws://")
    
    payload = {
        "From": phone_number,
        "CallerId": settings.EXOTEL_CALLER_ID,
        "Url": "http://my.exotel.com/datamooai2/exoml/start_voice/1223475",
        "StatusCallback": f"{settings.PUBLIC_URL}/api/v1/webhook/call-ended",
        "Record": "true"
    }

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                data=payload,
                auth=(settings.EXOTEL_API_KEY, settings.EXOTEL_TOKEN)
            )
            response.raise_for_status()
            data = response.json()
            return {"success": True, "data": data, "phone": phone_number}
    except httpx.HTTPStatusError as exc:
        logger.error(f"Error triggering call to {phone_number}: {exc.response.text}")
        return {"success": False, "error": exc.response.text, "phone": phone_number}
    except Exception as e:
        logger.error(f"Failed to trigger call to {phone_number}: {str(e)}")
        return {"success": False, "error": str(e), "phone": phone_number}

async def trigger_calls_concurrently(phone_numbers: List[str]):
    """
    Trigger calls to a list of numbers using asyncio.gather
    """
    import asyncio
    tasks = [trigger_outbound_call(num) for num in phone_numbers]
    results = await asyncio.gather(*tasks)
    return results
