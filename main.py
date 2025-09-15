from fastapi import FastAPI, UploadFile, File, Form, Request, HTTPException, Query
from fastapi.responses import RedirectResponse, FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pathlib import Path
import shutil
import os
from urllib.parse import urlencode

app = FastAPI()

# Mount static directory for css/js etc (optional)
app.mount("/static", StaticFiles(directory="static"), name="static")

# Setup Jinja2 templates directory
templates = Jinja2Templates(directory="templates")

# Upload root directory
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# Subfolders by type
DIRS = {
    "image": UPLOAD_DIR / "images",
    "video": UPLOAD_DIR / "videos",
    "doc": UPLOAD_DIR / "docs",
    "pdf": UPLOAD_DIR / "pdfs",
}

# Create subfolders if missing
for folder in DIRS.values():
    folder.mkdir(parents=True, exist_ok=True)

# Allowed MIME types per category
ALLOWED_TYPES = {
    "image": ["image/jpeg", "image/png", "image/gif"],
    "video": ["video/mp4", "video/quicktime"],
    "doc": [
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ],
    "pdf": ["application/pdf"],
}

@app.get("/", response_class=HTMLResponse)
async def index(request: Request, message: str = Query(None)):
    all_files = {ftype: sorted(os.listdir(DIRS[ftype])) for ftype in DIRS}
    return templates.TemplateResponse(
        "index.html", {"request": request, "files": all_files, "message": message}
    )

@app.post("/upload/")
async def upload_file(
    request: Request,
    file: UploadFile = File(...),
    file_type: str = Form(...),
):
    # Validate file_type
    if file_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Invalid file type selected.")

    # Validate MIME type
    if file.content_type not in ALLOWED_TYPES[file_type]:
        raise HTTPException(status_code=400, detail="Invalid file MIME type.")

    # Sanitize filename to avoid path traversal etc
    filename = os.path.basename(file.filename)

    dest = DIRS[file_type] / filename

    if dest.exists():
        raise HTTPException(status_code=400, detail="File with this name already exists.")

    with open(dest, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Redirect to home with success message
    params = urlencode({"message": f"Successfully uploaded {filename}."})
    return RedirectResponse(f"/?{params}", status_code=303)

@app.get("/download/{file_type}/{filename}")
async def download_file(file_type: str, filename: str):
    if file_type not in DIRS:
        raise HTTPException(status_code=400, detail="Invalid file type.")

    file_path = DIRS[file_type] / filename

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found.")

    return FileResponse(file_path, filename=filename)
