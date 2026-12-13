from fastapi import FastAPI
from pydantic import BaseModel, Field
from .audio_manager import AudioManager


def create_api(audio_manager: AudioManager) -> FastAPI:
    app = FastAPI(title="SonyCompanion", version="0.2.0")

    class PlayRequest(BaseModel):
        index: int | None = None

    class VolumeRequest(BaseModel):
        level: int = Field(..., ge=0, le=100)

    class EqRequest(BaseModel):
        band: int = Field(..., ge=0)
        gain: float = Field(..., ge=-12, le=12)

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
        return {"count": len(tracks), "Tracks": tracks}


    # controls playback play/pause with two different 
    @app.post("/api/audio/play")
    def play_audio(req: PlayRequest | None = None):
        if req and req.index is not None:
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
        new_vol = audio_manager.change_volume(req.level)
        return {"volume": new_vol}

    # control EQ
    @app.post("/api/audio/eq")
    def set_equalizer(req: EqRequest):
        audio_manager.set_equalizer_band(req.band, req.gain)
        return audio_manager.get_status()

    # rescan library
    @app.post("/api/audio/library/rescan")
    def rescan_library():
        tracks = audio_manager.scan_library()
        return {"count": len(tracks), "tracks": tracks}

    return app