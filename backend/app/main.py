import os
import uuid
from fastapi import FastAPI, Request, Form, UploadFile, File, Depends, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from .db import Base, engine, get_db
from . import models, crud
from .services import image_compare
import shutil
from pathlib import Path

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI()
# serve static assets (css, js)
app.mount("/static", StaticFiles(directory="app/static"), name="static")
# serve uploaded images
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")

templates = Jinja2Templates(directory="app/templates")

# create DB tables (for class/demo)
Base.metadata.create_all(bind=engine)

@app.get("/")
def home(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.post("/login")
def login(request: Request, student_id: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    user = crud.get_user_by_credentials(db, student_id, password)
    if not user:
        return templates.TemplateResponse("login.html", {"request": request, "error": "Invalid credentials"})
    # Not secure for production: using query params to pass user_id is only OK for a class demo.
    return RedirectResponse(url=f"/dashboard?user_id={user.id}", status_code=303)

@app.get("/dashboard")
def dashboard(request: Request, user_id: int, db: Session = Depends(get_db)):
    items = db.query(models.Item).order_by(models.Item.created_at.desc()).limit(20).all()
    return templates.TemplateResponse("dashboard.html", {"request": request, "items": items, "user_id": user_id})

@app.get("/upload")
def upload_get(request: Request, user_id: int):
    return templates.TemplateResponse("upload.html", {"request": request, "user_id": user_id})

def _make_unique_filename(original_filename: str) -> str:
    # preserve extension
    ext = ""
    if "." in original_filename:
        ext = "." + original_filename.rsplit(".", 1)[1]
    return f"{uuid.uuid4().hex}{ext}"

@app.post("/upload")
def upload_post(request: Request,
                user_id: int = Form(...),
                title: str = Form(...),
                description: str = Form(""),
                category: str = Form(""),
                status: str = Form("lost"),
                file: UploadFile = File(...),
                db: Session = Depends(get_db)):
    # create item
    item = crud.create_item(db, title=title, description=description, category=category, status=status)
    # generate safe unique filename
    save_name = _make_unique_filename(file.filename)
    save_path = UPLOAD_DIR / save_name
    with save_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    # compute phash
    try:
        phash = image_compare.compute_phash(str(save_path))
    except Exception:
        phash = None
    crud.add_image(db, item.id, save_name, phash=phash)
    return RedirectResponse(url=f"/item/{item.id}?user_id={user_id}", status_code=303)

@app.get("/item/{item_id}")
def item_detail(request: Request, item_id: int, user_id: int, db: Session = Depends(get_db)):
    item = crud.get_item_with_images(db, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return templates.TemplateResponse("results.html", {"request": request, "item": item, "user_id": user_id})

@app.post("/compare")
def compare(request: Request, user_id: int = Form(...), file: UploadFile = File(...), db: Session = Depends(get_db)):
    # save query image temporarily with unique name
    tmp_name = f"query_{uuid.uuid4().hex}_{file.filename}"
    tmp_path = UPLOAD_DIR / tmp_name
    with tmp_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    q_phash = None
    try:
        q_phash = image_compare.compute_phash(str(tmp_path))
    except Exception:
        q_phash = None
    images = crud.get_all_images(db)
    index = [(img.id, img.filename, img.phash) for img in images]
    results = image_compare.compare_query_to_index(q_phash, index) if q_phash else []
    out = []
    for img_id, fname, dist in results[:10]:
        img = db.query(models.Image).filter(models.Image.id == img_id).first()
        item = db.query(models.Item).filter(models.Item.id == img.item_id).first()
        out.append({"item": item, "image": img, "distance": dist})
    # optionally remove tmp file
    try:
        tmp_path.unlink(missing_ok=True)
    except Exception:
        pass
    return templates.TemplateResponse("compare_results.html", {"request": request, "results": out, "user_id": user_id})
