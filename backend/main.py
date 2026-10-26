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


if __name__ == "__main__":
    import uvicorn
    print("\n=======================================================")
    print("   EXAMGUARD AI - UNIVERSITY EXAM CELL PROCTORING API   ")
    print("   Streaming Live Labelled AI Video to Web Dashboard     ")
    print("=======================================================")
    uvicorn.run(app, host="0.0.0.0", port=8000)
