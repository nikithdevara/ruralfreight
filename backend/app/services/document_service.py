import hashlib
import uuid
from pathlib import Path
from uuid import UUID

from fastapi import UploadFile, status
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.permissions import get_owned_business
from app.integrations.storage import get_storage_backend
from app.models.document import Document
from app.models.user import User, UserRole
from app.repositories.document_repository import DocumentRepository
from app.repositories.shipment_repository import ShipmentRepository
from app.schemas.logistics import DocumentOut

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".webp"}
ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/webp",
}
ALLOWED_CATEGORIES = {"business_kyc", "shipment_doc", "vehicle_doc"}


def _matches_magic_bytes(ext: str, data: bytes) -> bool:
    if ext == ".pdf":
        return data.startswith(b"%PDF-")
    if ext == ".png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    if ext in {".jpg", ".jpeg"}:
        return data.startswith(b"\xff\xd8\xff")
    if ext == ".webp":
        return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    return False


async def upload_document(
    db: Session,
    *,
    current_user: User,
    file: UploadFile,
    category: str,
    business_id: UUID | None = None,
    shipment_id: UUID | None = None,
) -> DocumentOut:
    if category not in ALLOWED_CATEGORIES:
        raise AppError(
            code="INVALID_DOCUMENT_CATEGORY",
            message="Unsupported document category.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    raw_name = Path(file.filename or "upload").name
    if not raw_name or ".." in (file.filename or ""):
        raise AppError(
            code="UNSAFE_FILENAME",
            message="Invalid filename.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    ext = Path(raw_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise AppError(
            code="UNSUPPORTED_FILE_TYPE",
            message=f"File extension '{ext}' is not allowed.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    content_type = (file.content_type or "").lower()
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise AppError(
            code="UNSUPPORTED_CONTENT_TYPE",
            message=f"Content type '{content_type}' is not allowed.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    if business_id is not None:
        get_owned_business(business_id, current_user, db)

    if shipment_id is not None:
        shipment = ShipmentRepository(db).get_by_id(shipment_id)
        if shipment is None:
            raise AppError(
                code="NOT_FOUND",
                message="Shipment not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        get_owned_business(shipment.business_id, current_user, db)

    data = await file.read()
    if len(data) == 0:
        raise AppError(
            code="EMPTY_FILE",
            message="Uploaded file is empty.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    if len(data) > MAX_UPLOAD_BYTES:
        raise AppError(
            code="FILE_TOO_LARGE",
            message="File exceeds the 5 MB upload limit.",
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
        )
    if not _matches_magic_bytes(ext, data):
        raise AppError(
            code="INVALID_FILE_SIGNATURE",
            message="File content does not match the declared file type.",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    storage_key = f"{category}/{uuid.uuid4().hex}{ext}"
    checksum = hashlib.sha256(data).hexdigest()

    storage = get_storage_backend()
    storage.save_bytes(storage_key=storage_key, data=data)

    doc = Document(
        owner_user_id=current_user.id,
        business_id=business_id,
        shipment_id=shipment_id,
        category=category,
        original_filename=raw_name,
        storage_key=storage_key,
        content_type=content_type,
        size_bytes=len(data),
        sha256_checksum=checksum,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return DocumentOut.model_validate(doc)


def list_documents(
    db: Session,
    *,
    current_user: User,
    business_id: UUID | None = None,
    shipment_id: UUID | None = None,
) -> list[DocumentOut]:
    if business_id is not None:
        get_owned_business(business_id, current_user, db)
    if shipment_id is not None:
        shipment = ShipmentRepository(db).get_by_id(shipment_id)
        if shipment is None:
            raise AppError(
                code="NOT_FOUND",
                message="Shipment not found.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        get_owned_business(shipment.business_id, current_user, db)

    owner_filter = None if current_user.role == UserRole.ADMIN.value else current_user.id
    docs = DocumentRepository(db).list_for_user(
        owner_user_id=owner_filter,
        business_id=business_id,
        shipment_id=shipment_id,
    )
    return [DocumentOut.model_validate(d) for d in docs]


def download_document(
    db: Session,
    *,
    document_id: UUID,
    current_user: User,
) -> tuple[Document, bytes]:
    doc = DocumentRepository(db).get_by_id(document_id)
    if doc is None:
        raise AppError(
            code="NOT_FOUND",
            message="Document not found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    if current_user.role != UserRole.ADMIN.value and doc.owner_user_id != current_user.id:
        raise AppError(
            code="FORBIDDEN",
            message="You do not have permission to access this document.",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    data = get_storage_backend().read_bytes(storage_key=doc.storage_key)
    return doc, data
