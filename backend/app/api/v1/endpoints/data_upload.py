"""Data upload & dataset sync endpoints."""

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.data_ingestion.connectors import ingest_dataframe, read_dataframe_from_bytes
from app.database.session import get_db
from app.pipeline.status import run_reprocess_pipeline, sync_default_dataset

router = APIRouter(tags=["Data Ingestion"])


@router.post("/data/upload-csv")
async def upload_data_file(
    file: UploadFile = File(...),
    replace_existing: bool = Form(default=False),
    auto_reprocess: bool = Form(default=True),
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename.")

    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        raw_df = read_dataframe_from_bytes(file.filename, content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to parse file: {exc}")

    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else "csv"
    ingest_res = ingest_dataframe(
        db,
        raw_df,
        source_name=file.filename,
        source_type=ext,
        replace_existing=replace_existing,
    )
    if ingest_res["status"] != "success":
        return ingest_res

    processing = None
    if auto_reprocess:
        processing = run_reprocess_pipeline(db, retrain_model=replace_existing)

    return {
        **ingest_res,
        "processing": processing,
    }


@router.post("/data/sync")
def sync_dataset(replace_existing: bool = True, db: Session = Depends(get_db)):
    return sync_default_dataset(db, replace_existing=replace_existing)


@router.post("/data/reprocess")
def reprocess_data(retrain_model: bool = False, db: Session = Depends(get_db)):
    return run_reprocess_pipeline(db, retrain_model=retrain_model)
