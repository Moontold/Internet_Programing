from fastapi import APIRouter, Depends

from app.models import User
from app.routers.deps import get_current_user, get_vk_service
from app.schemas.base import OkResponse
from app.schemas.vk import VkResponse
from app.services.vk_service import VkService

router = APIRouter(prefix='/vk', tags=['vk'])


@router.get('', response_model=VkResponse, summary='Состояние привязки ВКонтакте')
async def vk_status(
    user: User = Depends(get_current_user),
    service: VkService = Depends(get_vk_service),
) -> VkResponse:
    return VkResponse(payload=await service.status(user=user))


@router.post('/code', response_model=VkResponse, summary='Выдать новый код привязки ВКонтакте')
async def issue_code(
    user: User = Depends(get_current_user),
    service: VkService = Depends(get_vk_service),
) -> VkResponse:
    return VkResponse(payload=await service.issue_code(user=user))


@router.delete('', response_model=OkResponse, summary='Отвязать ВКонтакте')
async def unlink(
    user: User = Depends(get_current_user),
    service: VkService = Depends(get_vk_service),
) -> OkResponse:
    await service.unlink(user=user)
    return OkResponse()
