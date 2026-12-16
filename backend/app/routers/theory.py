from fastapi import APIRouter, Depends, File as FormFile, Query, UploadFile

from app.models import User
from app.routers.deps import get_current_user, get_file_service, get_theory_service, require_tutor
from app.schemas.base import OkResponse
from app.schemas.file import FileResponse
from app.schemas.theory import (
    MaterialCreate, MaterialPatch, MaterialResponse, MoveRequest, SearchResponse, TopicCreate, TopicPatch,
    TopicResponse, TopicTreeResponse,
)
from app.services.file_service import FileService
from app.services.theory_service import TheoryService

router = APIRouter(prefix='/theory', tags=['theory'])


@router.get('/tree', response_model=TopicTreeResponse, summary='Дерево тем раздела «Теория»')
async def get_tree(
    user: User = Depends(get_current_user),
    service: TheoryService = Depends(get_theory_service),
) -> TopicTreeResponse:
    return TopicTreeResponse(payload=await service.tree(user=user))


@router.get('/search', response_model=SearchResponse, summary='Поиск по названиям тем и материалов')
async def search(
    q: str = Query(default=''),
    user: User = Depends(get_current_user),
    service: TheoryService = Depends(get_theory_service),
) -> SearchResponse:
    return SearchResponse(payload=await service.search(user=user, query=q))


@router.get('/topics/{topic_id}', response_model=TopicResponse, summary='Содержимое темы: подтемы и материалы')
async def get_topic(
    topic_id: int,
    user: User = Depends(get_current_user),
    service: TheoryService = Depends(get_theory_service),
) -> TopicResponse:
    return TopicResponse(payload=await service.topic(user=user, topic_id=topic_id))


@router.post('/topics', response_model=TopicResponse, dependencies=[Depends(require_tutor)], summary='Создать тему')
async def create_topic(body: TopicCreate, service: TheoryService = Depends(get_theory_service)) -> TopicResponse:
    return TopicResponse(payload=await service.create_topic(data=body))


@router.patch(
    '/topics/{topic_id}', response_model=TopicResponse, dependencies=[Depends(require_tutor)], summary='Переименовать тему'
)
async def rename_topic(
    topic_id: int,
    body: TopicPatch,
    service: TheoryService = Depends(get_theory_service),
) -> TopicResponse:
    return TopicResponse(payload=await service.rename_topic(topic_id=topic_id, data=body))


@router.delete(
    '/topics/{topic_id}', response_model=OkResponse, dependencies=[Depends(require_tutor)], summary='Удалить тему с поддеревом'
)
async def delete_topic(topic_id: int, service: TheoryService = Depends(get_theory_service)) -> OkResponse:
    await service.delete_topic(topic_id=topic_id)
    return OkResponse()


@router.post(
    '/topics/{topic_id}/move', response_model=OkResponse, dependencies=[Depends(require_tutor)], summary='Сдвинуть тему выше/ниже'
)
async def move_topic(
    topic_id: int,
    body: MoveRequest,
    service: TheoryService = Depends(get_theory_service),
) -> OkResponse:
    await service.move_topic(topic_id=topic_id, direction=body.direction)
    return OkResponse()


@router.get('/materials/{material_id}', response_model=MaterialResponse, summary='Открыть материал')
async def get_material(
    material_id: int,
    user: User = Depends(get_current_user),
    service: TheoryService = Depends(get_theory_service),
) -> MaterialResponse:
    return MaterialResponse(payload=await service.material(user=user, material_id=material_id))


@router.post(
    '/materials', response_model=MaterialResponse, dependencies=[Depends(require_tutor)], summary='Создать материал-черновик'
)
async def create_material(
    body: MaterialCreate,
    service: TheoryService = Depends(get_theory_service),
) -> MaterialResponse:
    return MaterialResponse(payload=await service.create_material(data=body))


@router.patch(
    '/materials/{material_id}',
    response_model=MaterialResponse,
    dependencies=[Depends(require_tutor)],
    summary='Обновить или опубликовать материал',
)
async def update_material(
    material_id: int,
    body: MaterialPatch,
    service: TheoryService = Depends(get_theory_service),
) -> MaterialResponse:
    return MaterialResponse(payload=await service.update_material(material_id=material_id, data=body))


@router.delete(
    '/materials/{material_id}', response_model=OkResponse, dependencies=[Depends(require_tutor)], summary='Удалить материал'
)
async def delete_material(material_id: int, service: TheoryService = Depends(get_theory_service)) -> OkResponse:
    await service.delete_material(material_id=material_id)
    return OkResponse()


@router.post(
    '/materials/{material_id}/move',
    response_model=OkResponse,
    dependencies=[Depends(require_tutor)],
    summary='Сдвинуть материал выше/ниже',
)
async def move_material(
    material_id: int,
    body: MoveRequest,
    service: TheoryService = Depends(get_theory_service),
) -> OkResponse:
    await service.move_material(material_id=material_id, direction=body.direction)
    return OkResponse()


@router.post('/materials/{material_id}/files', response_model=FileResponse, summary='Прикрепить файл к материалу')
async def upload_material_file(
    material_id: int,
    file: UploadFile = FormFile(...),
    user: User = Depends(require_tutor),
    service: FileService = Depends(get_file_service),
) -> FileResponse:
    return FileResponse(payload=await service.upload_to_material(material_id=material_id, upload=file, user_id=user.id))


@router.delete(
    '/materials/{material_id}/files/{file_id}',
    response_model=OkResponse,
    dependencies=[Depends(require_tutor)],
    summary='Удалить файл материала',
)
async def delete_material_file(
    material_id: int,
    file_id: int,
    service: FileService = Depends(get_file_service),
) -> OkResponse:
    await service.remove_from_material(material_id=material_id, file_id=file_id)
    return OkResponse()
