import os
import uuid
import boto3
from dotenv import load_dotenv
from botocore.config import Config
from sqlalchemy.orm import Session
from fastapi import FastAPI, File, Form, HTTPException, UploadFile, Depends
from .database import Base, engine, get_db
from .models import ImageRecord
from mangum import Mangum

load_dotenv()

Base.metadata.create_all(bind=engine)

app = FastAPI(title="AWS FastAPI Image Upload Service")
handler = Mangum(app)

S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME")
AWS_REGION = os.getenv("AWS_REGION")

s3_client = boto3.client(
    "s3",
    region_name=AWS_REGION,
    config=Config(signature_version="s3v4"),
)

EXTENSIONES_PERMITIDAS = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
}


@app.post("/upload")
async def upload_image(
    username: str = Form(...),
    image: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if image.content_type not in EXTENSIONES_PERMITIDAS:
        raise HTTPException(
            status_code=415,
            detail="Extensión de archivo no permitida. Solo se permiten PNG y JPEG.",
        )

    original_filename = image.filename

    if not original_filename:
        raise HTTPException(
            status_code=400,
            detail="La imagen debe tener un nombre de archivo válido.",
        )

    extension = EXTENSIONES_PERMITIDAS[image.content_type]
    safe_filename = f"{uuid.uuid4()}{extension}"
    s3_key = f"{username}/{safe_filename}"

    try:
        s3_client.upload_fileobj(
            image.file,
            S3_BUCKET_NAME,
            s3_key,
            ExtraArgs={"ContentType": image.content_type},
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error cargando imagen: {str(e)}",
        )

    record = ImageRecord(
        username=username,
        image_name=safe_filename,
        s3_key=s3_key,
    )

    db.add(record)
    db.commit()
    db.refresh(record)

    return {
        "message": "Imagen cargada exitosamente.",
        "id": record.id,
        "username": record.username,
        "image_name": record.image_name,
        "s3_key": record.s3_key,
        "created_at": record.created_at,
    }


@app.get("/image")
def get_image(
    username: str,
    image_name: str,
    db: Session = Depends(get_db),
):
    record = (
        db.query(ImageRecord)
        .filter(
            ImageRecord.username == username,
            ImageRecord.image_name == image_name,
        )
        .first()
    )

    if not record:
        raise HTTPException(
            status_code=404,
            detail="Ninguna imagen encontrada para el usuario y nombre de imagen proporcionados.",
        )

    try:
        presigned_url = s3_client.generate_presigned_url(
            ClientMethod="get_object",
            Params={
                "Bucket": S3_BUCKET_NAME,
                "Key": record.s3_key,
            },
            ExpiresIn=3600,
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generando URL: {str(e)}",
        )

    return {
        "username": record.username,
        "image_name": record.image_name,
        "s3_key": record.s3_key,
        "url": presigned_url,
        "created_at": record.created_at,
    }