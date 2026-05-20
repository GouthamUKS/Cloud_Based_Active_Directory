from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from cloud_ad.api.deps import require_permission
from cloud_ad.database import get_db
from cloud_ad.models.user import User
from cloud_ad.schemas.provisioning import (
    DeprovisionRequest,
    DeprovisioningResult,
    ProvisionRequest,
    ProvisioningResult,
)
from cloud_ad.services.provisioning import ProvisioningService

router = APIRouter(prefix="/provisioning", tags=["provisioning"])


@router.post("/provision", response_model=ProvisioningResult, status_code=status.HTTP_201_CREATED)
def provision_access(
    payload: ProvisionRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permission("provisioning:write")),
) -> ProvisioningResult:
    try:
        return ProvisioningService(db).provision(payload, actor_id=actor.id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/deprovision", response_model=DeprovisioningResult)
def deprovision_access(
    payload: DeprovisionRequest,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permission("provisioning:write")),
) -> DeprovisioningResult:
    try:
        return ProvisioningService(db).deprovision(payload, actor_id=actor.id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.delete("/deprovision-all/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def deprovision_all(
    user_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(require_permission("provisioning:write")),
) -> None:
    try:
        ProvisioningService(db).deprovision_all(user_id, actor_id=actor.id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
