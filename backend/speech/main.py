"""Speech service: voice to text, and text to voice."""

from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Request, Response

import service
from auth import UserId, require_service_key
from database import Db, open_connections
from schemas import TranscriptionReply, VoiceRequest

app = FastAPI(title="Speech service", lifespan=open_connections)


async def read_audio(request: Request) -> bytes:
    """Reads the recording into memory. A form upload could be written to disk, so none is used."""
    audio = bytearray()
    async for part in request.stream():
        audio += part
        if len(audio) > service.MAX_SIZE:
            raise HTTPException(413, "The recording is too long.")
    return bytes(audio)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/speech")
async def transcribe(request: Request, user_id: UserId, db: Db) -> TranscriptionReply:
    return TranscriptionReply(text=await service.transcribe(db, user_id, await read_audio(request)))


@app.post("/api/speech/voice")
async def read_aloud(data: VoiceRequest, user_id: UserId) -> Response:
    """The text as an MP3 file, in the voice of the interviewer."""
    return Response(await service.read_aloud(user_id, data.text), media_type="audio/mpeg")


# Only for other services


@app.delete("/internal/users/{user_id}", status_code=204, dependencies=[Depends(require_service_key)])
async def delete_user_data(user_id: UUID, db: Db) -> None:
    await service.delete_user_data(db, user_id)
