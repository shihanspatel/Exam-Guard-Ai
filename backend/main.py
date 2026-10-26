import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from api.routes import router

app = FastAPI(title="ExamGuard AI API")

# Configure CORS for frontend connection
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure incidents directory exists and mount it
incidents_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "incidents")
os.makedirs(incidents_dir, exist_ok=True)
app.mount("/incidents", StaticFiles(directory=incidents_dir), name="incidents")

# Mount labelled test outputs for proofs gallery
labelled_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runs", "detect", "model_output3")
if os.path.exists(labelled_dir):
    app.mount("/labelled_output", StaticFiles(directory=labelled_dir), name="labelled_output")

# Include API endpoints from the api module
app.include_router(router, prefix="/api")

@app.get("/")
async def root():
    return {"message": "Welcome to ExamGuard AI API", "status": "online"}


@app.on_event("shutdown")
def on_shutdown():
    from api.routes import shutdown_server
    shutdown_server()


if __name__ == "__main__":
    import uvicorn
    import sys
    import signal
    from api.routes import shutdown_server

    def handle_exit(sig=None, frame=None):
        print("\n[INFO] Ctrl+C received. Stopping ExamGuard AI immediately...")
        shutdown_server()
        sys.exit(0)

    try:
        signal.signal(signal.SIGINT, handle_exit)
        if hasattr(signal, "SIGTERM"):
            signal.signal(signal.SIGTERM, handle_exit)
    except Exception:
        pass

    print("\n=======================================================")
    print("   EXAMGUARD AI - UNIVERSITY EXAM CELL PROCTORING API   ")
    print("   Streaming Live Labelled AI Video to Web Dashboard     ")
    print("=======================================================")

    try:
        config = uvicorn.Config(app=app, host="0.0.0.0", port=8000, loop="asyncio")
        server = uvicorn.Server(config)
        server.run()
    except (KeyboardInterrupt, SystemExit):
        handle_exit()
