from fastapi import APIRouter, Depends, Header, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.modules.transfers import service
from app.modules.transfers.schemas import TransferCreate, TransferRead

router = APIRouter(prefix="/transfers", tags=["transfers"])


@router.post("", response_model=TransferRead, status_code=status.HTTP_201_CREATED)
async def create_transfer(
    payload: TransferCreate,
    response: Response,
    idempotency_key: str = Header(alias="Idempotency-Key", min_length=1, max_length=255),
    session: AsyncSession = Depends(get_session),
) -> TransferRead:
    body, _created = await service.create_transfer(session, payload, idempotency_key)
    response.status_code = status.HTTP_201_CREATED
    return TransferRead.model_validate(body)
