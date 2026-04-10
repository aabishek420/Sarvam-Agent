import io
import pandas as pd
from typing import List
from fastapi import FastAPI, UploadFile, File, Form, Depends, WebSocket, HTTPException, BackgroundTasks, Request
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from config import settings
from database import init_db, get_db
from models import CallLog
from services.telephony import trigger_calls_concurrently
from services.ai_stream import handle_voice_stream, generate_transcript

app = FastAPI(title="Automated Multilingual Outbound Call Center")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    await init_db()

@app.api_route("/api/v1/exoml", methods=["GET", "POST"])
async def generate_exoml(request: Request):
    """
    Exotel requires the 'Url' parameter to return an HTTP XML response (Exoml). 
    It cannot accept a ws:// URL directly in the POST payload!
    """
    wss_url = settings.PUBLIC_URL.replace("https://", "wss://").replace("http://", "ws://")
    xml_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Start>
        <Stream url="{wss_url}/ws/voice-agent" />
    </Start>
    <Pause length="3600" />
</Response>"""
    return Response(content=xml_content, media_type="application/xml")

@app.post("/api/v1/campaign/upload")
async def upload_campaign_file(file: UploadFile = File(...), db: AsyncSession = Depends(get_db)):
    if not file.filename.endswith('.xlsx'):
        raise HTTPException(status_code=400, detail="Only .xlsx files are supported")
        
    contents = await file.read()
    df = pd.read_excel(io.BytesIO(contents))
    
    if "phone_number" not in df.columns:
        raise HTTPException(status_code=400, detail="The file must contain a 'phone_number' column")
        
    # Limit to 5 numbers as per requirements
    phone_numbers = df["phone_number"].dropna().astype(str).tolist()[:5]
    
    # Save queued calls to DB
    for num in phone_numbers:
        new_call = CallLog(phone_number=num, status="queued")
        db.add(new_call)
    await db.commit()
    
    # Trigger Exotel concurrent calls
    trigger_results = await trigger_calls_concurrently(phone_numbers)
    
    # Update DB with exact results
    for res in trigger_results:
        stmt = select(CallLog).where(CallLog.phone_number == res['phone']).where(CallLog.status == 'queued').order_by(CallLog.id.desc())
        db_res = await db.execute(stmt)
        record = db_res.scalars().first()
        if record:
            if res['success']:
                record.status = "in-progress"
                record.call_sid = res['data'].get('Call', {}).get('Sid', '')
            else:
                record.status = "failed"
                record.transcript = f"API Error: {res['error']}"
    await db.commit()
    
    return {"message": f"Queued {len(phone_numbers)} calls.", "trigger_results": trigger_results}

@app.post("/api/v1/webhook/call-ended")
async def call_ended_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    Webhook exposed to Exotel. Will receive multipart/form-data.
    """
    form_data = await request.form()
    CallSid = form_data.get("CallSid")
    To = form_data.get("To")
    Status = form_data.get("Status")
    RecordingUrl = form_data.get("RecordingUrl")
    stmt = select(CallLog).where(CallLog.call_sid == CallSid)
    result = await db.execute(stmt)
    call_log = result.scalars().first()
    
    if not call_log:
        # We might not have saved CallSid on outbound trigger if we couldn't parse it reliably,
        # but typically we'd update by phone number if we had to. Or we update the specific SID.
        # For simplicity, if we don't have SID match, we try phone number match that is in-progress
        stmt_num = select(CallLog).where(CallLog.phone_number == To).order_by(CallLog.id.desc())
        res_num = await db.execute(stmt_num)
        call_log = res_num.scalars().first()
    
    if call_log:
        call_log.call_sid = CallSid
        call_log.status = Status
        call_log.recording_url = RecordingUrl
        
        if RecordingUrl:
            # Generate transcript via Sarvam Batch model (mocked here)
            transcript = await generate_transcript(RecordingUrl)
            call_log.transcript = transcript
            
        await db.commit()
        
    return {"status": "success"}

@app.get("/api/v1/calls")
async def get_calls(db: AsyncSession = Depends(get_db)):
    """ Endpoint for the frontend to poll logs """
    stmt = select(CallLog).order_by(CallLog.id.desc()).limit(50)
    result = await db.execute(stmt)
    calls = result.scalars().all()
    return calls

@app.websocket("/ws/voice-agent")
async def voice_agent_ws(websocket: WebSocket):
    """
    The Real-Time Audio Bridge.
    Expects json messages with 'event': 'start' | 'media' | 'stop'
    """
    await handle_voice_stream(websocket)
