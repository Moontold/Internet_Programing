from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

from app.schemas.base import BaseResponse

VkUnlinkReason = Literal['messages_forbidden']


class VkStatus(BaseModel):
    enabled: bool = Field(default=False, description='Включён ли бот ВКонтакте на сервере')
    linked: bool = Field(default=False, description='Привязан ли диалог ВКонтакте')
    community_url: Optional[str] = Field(default=None, description='Ссылка на диалог с сообществом')
    code: Optional[str] = Field(default=None, description='Выданный код привязки')
    code_expires_at: Optional[datetime] = Field(default=None, description='Когда код привязки истекает')
    unlinked_reason: Optional[VkUnlinkReason] = Field(
        default=None,
        description='Причина автоматического снятия привязки (например, messages_forbidden)',
    )


class VkResponse(BaseResponse):
    payload: VkStatus = Field(default_factory=VkStatus, description='Состояние привязки ВКонтакте')
