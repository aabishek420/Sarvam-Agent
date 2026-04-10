import json
import base64
import asyncio
from fastapi import WebSocket, WebSocketDisconnect
from config import settings

from sarvam_conv_ai_sdk import (
    AsyncSamvaadAgent,
    InteractionType,
    InteractionConfig
)
from sarvam_conv_ai_sdk.messages.config import UserIdentifierType
from sarvam_conv_ai_sdk.messages.audio import ServerAudioChunkMsg
from sarvam_conv_ai_sdk.messages.events import ServerEventBase
from pydantic import SecretStr

async def handle_voice_stream(websocket: WebSocket):
    await websocket.accept()
    print("🚨 [1] WEBSOCKET CONNECTED! INITIALIZING SDK... 🚨")
    
    # 1. Setup Configuration for the AI Agent
    # The new SDK explicitly requires direct InteractionConfig instantiation
    config = InteractionConfig(
        user_identifier_type=UserIdentifierType.PHONE_NUMBER,
        user_identifier="Abi",
        org_id="1",
        workspace_id="1",
        app_id=settings.SARVAM_APP_ID,
        interaction_type=InteractionType.CALL,
        sample_rate=8000,
        agent_variables={},
        initial_language_name="English"
    )

    # 2. Prepare the AsyncSamvaadAgent with callbacks
    agent = None

    async def on_audio_chunk(chunk: ServerAudioChunkMsg):
        # 🎙️ When Sarvam generates AI speech (TTS), it hits this callback!
        try:
            raw_b64 = chunk.audio_base64
            # Plumb it securely down to Exotel
            await websocket.send_text(json.dumps({
                "event": "media",
                "media": {
                    "payload": raw_b64
                }
            }))
        except Exception as e:
            print(f"Error sending audio: {e}")

    async def on_event(event: ServerEventBase):
        print(f"⚡ SDK Event: {event}")

    try:
        # Initialize the actual conversational SDK
        agent = AsyncSamvaadAgent(
            api_key=SecretStr(settings.SARVAM_API_KEY),
            config=config,
            audio_callback=on_audio_chunk,
            event_callback=on_event
        )

        print("⚡ Starting Agent connection to Sarvam...")
        await agent.start()
        print("✅ Agent actively listening...")

        while True:
            # Wait for data from Exotel WebSocket
            message = await websocket.receive_text()
            data = json.loads(message)
            event_type = data.get("event")
            
            if event_type == "media":
                # Exotel sends Base64 encoded audio
                b64_packet = data.get("media", {}).get("payload")
                if b64_packet:
                    audio_bytes = base64.b64decode(b64_packet)
                    
                    # Feed raw bytes to the SDK's continuous stream buffer
                    if agent.is_connected():
                        await agent.send_audio(audio_bytes)
                    
            elif event_type == "stop":
                print("🚨 [3] EXOTEL STREAM STOPPED! 🚨")
                break
                
    except WebSocketDisconnect:
        print("🔴 WEBSOCKET DISCONNECTED")
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
    finally:
        if agent:
            await agent.stop()
        print("🏁 Session cleaned up.")

async def generate_transcript(recording_url: str) -> str:
    return "Transcript placeholder."
