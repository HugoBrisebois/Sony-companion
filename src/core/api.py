from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .audio_manager import AudioManager
from pathlib import Path

def create_api(audio_manager: AudioManager) -> FastAPI:
    app = FastAPI(title="SonyCompanion", version="0.2.0")
    web_dir = Path(__file__).resolve().parents[1] / "web"

    # Serve files such as app.js and style.css under /static/...
    app.mount("/static", StaticFiles(directory=web_dir), name="static")

    # Serve the page itself when the browser requests /
    @app.get("/", include_in_schema=False)
    def dashboard():
        return FileResponse(web_dir / "index.html")

    class PlayRequest(BaseModel):
        index: int | None = None

    class VolumeRequest(BaseModel):
        level: int = Field(..., ge=0, le=100)

    class EqRequest(BaseModel):
        band: int = Field(..., ge=0)
        gain: float = Field(..., ge=-12, le=12)

    # -- static web serving -- 
    @app.get("/static", include_in_schema=False)
    def dashboard():
        return FileResponse(web_dir / "index.html")

    # -- Audio Routes --

    # gets status audio status
    @app.get("/api/audio/status")
    def get_audio_status():
        return audio_manager.get_status()

    # gets the library and returns it
    @app.get("/api/audio/library")
    def get_library(q: str = ""):
        tracks = [p.name for p in audio_manager.playlist]
        if q:
            tracks = [t for t in tracks if q.lower() in t.lower()]
        return {"count": len(tracks), "tracks": tracks}

    @app.get("/api/audio/library/items")
    def get_library_items():
        tracks = [
            {"index": index, "name": track.name}
            for index, track in enumerate(audio_manager.playlist)
        ]
        return {"count": len(tracks), "tracks": tracks}

    # controls playback play/pause with two different 
    @app.post("/api/audio/play")
    def play_audio(req: PlayRequest | None = None):
        if req and req.index is not None:
            if not 0 <= req.index < len(audio_manager.playlist):
                raise HTTPException(status_code=404, detail="Track index out of range")
            audio_manager.play_index(req.index)
        else:
            audio_manager.toggle_play_pause()
        return audio_manager.get_status()


    # skip and previous controls
    @app.post("/api/audio/next")
    def next_track():
        audio_manager.next_track()
        return audio_manager.get_status()

    @app.post("/api/audio/previous")
    def previous_track():
        audio_manager.previous_track()
        return audio_manager.get_status()

    # control the volume
    @app.post("/api/audio/volume")
    def set_volume(req: VolumeRequest):
        try:
            new_vol = audio_manager.change_volume(req.level)
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return {"volume": new_vol}

    # control EQ
    @app.post("/api/audio/eq")
    def set_equalizer(req: EqRequest):
        try:
            audio_manager.set_equalizer_band(req.band, req.gain)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return audio_manager.get_status()

    # rescan library
    @app.post("/api/audio/library/rescan")
    def rescan_library():
        try:
            tracks = audio_manager.scan_library()
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except OSError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return {"count": len(tracks), "tracks": tracks}

    return app