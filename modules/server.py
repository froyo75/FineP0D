from fastapi import FastAPI, HTTPException, Request, Response, Header, Depends, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from modules.dataset import handle_dataset
from modules.tune import handle_tune
from modules.model import handle_model
from modules.log import handle_log
from modules.notify import get_manager, set_loop
from pydantic import BaseModel
from modules.session import Session
from pathlib import Path
import json
from utils.logger import get_logger
import asyncio

server_logger = get_logger("Server")
session = Session()

@asynccontextmanager
async def lifespan(app: FastAPI):
    set_loop(asyncio.get_running_loop())
    server_logger.info(f"Session key => {session.session_key}")
    yield

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)

def require_json(content_type: str = Header(..., alias="Content-Type")):
    if not content_type.lower().startswith("application/json"):
        return Response(content="Content-Type must be application/json", status_code=415)

def serve_file(archive_path: str, file_type: str, no_cache: bool = False):
    if file_type == "gzip":
        media_type = "application/gzip"
    elif file_type == "log":
        media_type = "text/plain"
    elif file_type == "yaml":
        media_type = "text/yaml"

    headers = {}

    if no_cache:
        headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
        headers["Pragma"] = "no-cache"

    return FileResponse(
        path=archive_path,
        filename=Path(archive_path).name,
        media_type=media_type,
        headers=headers if headers else None,
    )

# Request body schemas
class ModelRequest(BaseModel):
    name: str = None
    action: str
    mode: str = None
    lora: bool = None
    options: str = None

class DatasetRequest(BaseModel):
    name: str
    action: str
    from_hf: bool

class TuneRequest(BaseModel):
    name: str = None
    action: str
    dataset: str = None
    options: str = None

@app.middleware("http")
async def check_session(request: Request, call_next):
    if request.url.path in ("/health", "/ws"):
        return await call_next(request)
    session_key = request.headers.get("X-Session-Key")
    if not session.authenticate(session_key):
        return Response(content="Forbidden", status_code=403)
    return await call_next(request)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["POST", "GET"],
    allow_headers=["Content-Type", "X-Session-Key", "ngrok-skip-browser-warning"], # header to bypass the ngrok reminder
)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket for notifications with authentication."""
    await websocket.accept()
    try:
        data = await websocket.receive_text()
        payload = json.loads(data) if data else {}
        session_key = payload.get("X-Session-Key")
        if not session.authenticate(session_key):
            await websocket.close(code=4001)
            return
    except (json.JSONDecodeError, WebSocketDisconnect):
        await websocket.close(code=4001)
        return
    manager = get_manager()
    manager.add(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(websocket)

@app.get("/")
def read_root():
    raise HTTPException(status_code=403, detail="Forbidden")

@app.get("/health")
def health_check(request: Request):
    return Response(content="FineP0D server is running", status_code=200)

@app.get("/model/list")
async def list_models(request: Request):
    return await handle_model(None, "list", None, None, None, None)

@app.get("/model/download")
async def download_model(request: Request, name: str):
    output = await handle_model(name, "download", None, None, None, None)
    success = output.get("success")
    message = output.get("message")
    archive_path = output.get("data").get("archive_path")
    if not success:
        raise HTTPException(status_code=400, detail=message)
    return serve_file(archive_path, "gzip")

@app.post("/model/upload", dependencies=[Depends(require_json)])
async def upload_model(request: Request, file: UploadFile):
    return await handle_model(file.filename, "upload", None, None, None, file)

@app.post("/model", dependencies=[Depends(require_json)])
async def interact_model(request: Request,  body: ModelRequest):
    return await handle_model(body.name, body.action, body.mode, body.lora, body.options, None)

@app.post("/dataset", dependencies=[Depends(require_json)])
async def interact_dataset(request: Request,  body: DatasetRequest):
    return await handle_dataset(body.name, body.action, body.from_hf, None)

@app.get("/dataset/list")
async def list_datasets(request: Request):
    return await handle_dataset(None, "list", False, None)

@app.post("/dataset/upload", dependencies=[Depends(require_json)])
async def upload_dataset(request: Request, file: UploadFile):
    return await handle_dataset(file.filename, "upload", False, file)

@app.post("/tune", dependencies=[Depends(require_json)])
async def interact_tune(request: Request,  body: TuneRequest):
    return await handle_tune(body.name, body.action, body.dataset, body.options, None)

@app.get("/tune/list")
async def list_tunes(request: Request):
    return await handle_tune(None, "list", None, None, None)

@app.post("/tune/upload", dependencies=[Depends(require_json)])
async def upload_tune(request: Request, file: UploadFile):  
    return await handle_tune(file.filename, "upload", None, None, file)

@app.get("/tune/status")
async def current_status(request: Request):
    return await handle_tune(None, "status", None, None, None)

@app.get("/tune/download")
async def download_tune(request: Request, name: str):
    output = await handle_tune(name, "download", None, None, None)
    success = output.get("success")
    message = output.get("message")
    config_path = output.get("data").get("config_path")
    if not success:
        raise HTTPException(status_code=400, detail=message)
    return serve_file(config_path, "yaml", no_cache=True)

@app.get("/logs/reset")
async def reset_log(request: Request):
    return await handle_log("reset")

@app.get("/logs/download")
async def download_log(request: Request):
    output = await handle_log("download")
    success = output.get("success")
    message = output.get("message")
    log_filepath = output.get("data").get("log_filepath")
    if not success:
        raise HTTPException(status_code=400, detail=message)
    return serve_file(log_filepath, "log", no_cache=True)