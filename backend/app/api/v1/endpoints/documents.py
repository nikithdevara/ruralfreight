from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.core.permissions import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.logistics import DocumentOut
from app.services.document_service import download_document, list_documents, upload_document

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document_endpoint(
    file: UploadFile = File(...),
    category: str = Form(...),
    business_id: UUID | None = Form(default=None),
    shipment_id: UUID | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentOut:
    return await upload_document(
        db,
        current_user=current_user,
        file=file,
        category=category,
        business_id=business_id,
        shipment_id=shipment_id,
    )


@router.get("", response_model=list[DocumentOut])
def list_documents_endpoint(
    business_id: UUID | None = Query(default=None, alias="businessId"),
    shipment_id: UUID | None = Query(default=None, alias="shipmentId"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DocumentOut]:
    return list_documents(
        db,
        current_user=current_user,
        business_id=business_id,
        shipment_id=shipment_id,
    )


@router.get("/{document_id}/download")
def download_document_endpoint(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    doc, data = download_document(db, document_id=document_id, current_user=current_user)
    return Response(
        content=data,
        media_type=doc.content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{doc.original_filename}"'
        },
    )
