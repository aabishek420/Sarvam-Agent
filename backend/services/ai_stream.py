import json
import httpx
from fastapi import WebSocket, WebSocketDisconnect
from config import settings

async def handle_voice_stream(websocket: WebSocket):
    await websocket.accept()
    print("[1] WEBSOCKET CONNECTED! ")
    
    try:
        # 1. Define your simple greeting
        greeting_text = "Namaste! This is a real-time greeting from Sarvam AI. Your Exotel connection is working perfectly."
        print(f"⏳ Generating Sarvam Voice: '{greeting_text}'")
        
        # 2. Call Sarvam's TTS API using only your API Key
        headers = {
            "api-subscription-key": settings.SARVAM_API_KEY,
            "Content-Type": "application/json"
        }
        
        tts_payload = {
            "inputs": [greeting_text],
            "target_language_code": "hi-IN",
            "speaker": "priya",
            "pace": 1.0,
            "speech_sample_rate": 8000,  # 8000Hz is required for Exotel telephony
            "enable_preprocessing": True,
            "model": "bulbul:v3"
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.sarvam.ai/text-to-speech",
                headers=headers,
                json=tts_payload,
                timeout=10.0
            )
            
        ai_audio_b64 = None
        if response.status_code == 200:
            ai_audio_b64 = response.json()["audios"][0]
            print("Sarvam Voice Successfully Generated!")
        else:
            print(f" Sarvam API Error: {response.text}")
            
        # 3. Wait for Exotel and Play the Audio
        while True:
            message = await websocket.receive_text()
            data = json.loads(message)
            event_type = data.get("event")
            
            if event_type == "start":
                print("[2] EXOTEL IS READY. PLAYING GREETING! ")
                if ai_audio_b64:
                    # Send the Sarvam voice straight to the phone!
                    await websocket.send_text(json.dumps({
                        "event": "media",
                        "media": {"payload": ai_audio_b64}
                    }))
                    print("🔊 Audio sent to caller's ear!")
                    
            elif event_type == "stop":
                print("[3] CALL ENDED! ")
                break
                
    except WebSocketDisconnect:
        print(" WEBSOCKET DISCONNECTED")
    except Exception as e:
        print(f"ERROR: {str(e)}")

async def generate_transcript(recording_url: str) -> str:
    return "Not using STT for this test."
