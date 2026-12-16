import { ActionIcon, Badge, Box, Button, Card, Group, Loader, Modal, Stack, Text, TextInput } from '@mantine/core';
import { modals } from '@mantine/modals';
import { notifications } from '@mantine/notifications';
import { useState, type KeyboardEvent, type MouseEvent } from 'react';
import { useNavigate, useParams } from 'react-router-dom';

import {
  useCreateMaterial,
  useCreateTopic,
  useDeleteMaterial,
  useDeleteTopic,
  useMoveMaterial,
  useMoveTopic,
  useRenameTopic,
  useTheoryTree,
  useTopic,
} from '../../../api/theory';
import type { MaterialShort, MoveDirection, TopicNode } from '../../../api/types';
import { useAuth } from '../../../auth/AuthContext';
import { TheoryCrumbs } from '../../../components/TheoryCrumbs';
import { ArrowDownIcon, ArrowUpIcon, DotsIcon, FileIcon, FolderIcon, UpIcon } from '../../../components/TheoryIcons';
import { TheoryRowMenu, type MenuAnchor, type RowTarget } from '../../../components/TheoryRowMenu';
import { TheorySearch } from '../../../components/TheorySearch';
import { TopicTree } from '../../../components/TopicTree';
import { fmtDate } from '../../../lib/dates';
import { plural } from '../../../lib/format';

type NameDialog = { kind: 'topic' | 'material' | 'rename'; id?: number; initial?: string } | null;

const MATERIAL_FORMS: [string, string, string] = ['материал', 'материала', 'материалов'];
const FILE_FORMS: [string, string, string] = ['файл', 'файла', 'файлов'];

const DIALOG_TITLES: Record<NonNullable<NameDialog>['kind'], string> = {
  topic: 'Новая тема',
  material: 'Новый материал',
  rename: 'Переименовать тему',
};

const topicPath = (id: number | null) => (id === null ? '/theory' : `/theory/topics/${id}`);

const countSubtopics = (node: TopicNode): number =>
  node.children.reduce((sum, child) => sum + 1 + countSubtopics(child), 0);

const materialsText = (count: number) => `${count} ${plural(count, MATERIAL_FORMS)}`;

export function TheoryPage() {
  const params = useParams();
  const topicId = params.topicId ? Number(params.topicId) : null;
  const { user } = useAuth();
  const canEdit = user?.role === 'tutor';
  const navigate = useNavigate();

  const tree = useTheoryTree();
  const topic = useTopic(topicId);
  const createTopic = useCreateTopic();
  const renameTopic = useRenameTopic();
  const deleteTopic = useDeleteTopic();
  const moveTopic = useMoveTopic();
  const createMaterial = useCreateMaterial();
  const deleteMaterial = useDeleteMaterial();
  const moveMaterial = useMoveMaterial();

  const [dialog, setDialog] = useState<NameDialog>(null);
  const [name, setName] = useState('');
  const [menu, setMenu] = useState<MenuAnchor | null>(null);
  const onError = (error: Error) => notifications.show({ color: 'red', message: error.message });

  const countOf = (node: TopicNode) => (canEdit ? node.total_count : node.published_count);
  const topicDetails = (node: TopicNode) => {
    const total = materialsText(countOf(node));
    if (!canEdit || node.published_count === node.total_count) return total;
    return `${total}, черновиков: ${node.total_count - node.published_count}`;
  };

  const openDialog = (next: NonNullable<NameDialog>) => {
    setName(next.initial ?? '');
    setDialog(next);
  };

  const submitDialog = () => {
    const title = name.trim();
    if (!dialog || !title) return;
    if (dialog.kind === 'topic') {
      createTopic.mutate({ parent_id: topicId, title }, { onSuccess: () => setDialog(null), onError });
    } else if (dialog.kind === 'rename' && dialog.id !== undefined) {
      renameTopic.mutate({ id: dialog.id, title }, { onSuccess: () => setDialog(null), onError });
    } else if (dialog.kind === 'material' && topicId !== null) {
      createMaterial.mutate(
        { topic_id: topicId, title },
        { onSuccess: (created) => navigate(`/theory/materials/${created.id}/edit`), onError },
      );
    }
  };

  const topics: TopicNode[] = topicId === null ? (tree.data ?? []) : (topic.data?.children ?? []);
  const materials: MaterialShort[] = topic.data?.materials ?? [];
  const dialogBusy = createTopic.isPending || renameTopic.isPending || createMaterial.isPending;
  const loaded = topicId === null ? tree.isSuccess : topic.isSuccess;
  const parentPath = topic.data ? topicPath(topic.data.parent_id) : '/theory';

  const openTarget = (target: RowTarget) =>
    navigate(target.kind === 'topic' ? topicPath(target.item.id) : `/theory/materials/${target.item.id}`);

  const moveTarget = (target: RowTarget, direction: MoveDirection) => {
    if (target.kind === 'topic') moveTopic.mutate({ id: target.item.id, direction }, { onError });
    else moveMaterial.mutate({ id: target.item.id, direction }, { onError });
  };

  const confirmDeleteTopic = (node: TopicNode) =>
    modals.openConfirmModal({
      title: 'Удалить тему',
      children: (
        <Text size="sm">
          Удалить тему «{node.title}»? Вместе с ней удалятся подтем: {countSubtopics(node)}, материалов:{' '}
          {node.total_count}, файлов: {node.files_count}. Действие нельзя отменить.
        </Text>
      ),
      labels: { confirm: 'Удалить', cancel: 'Отмена' },
      confirmProps: { color: 'red' },
      onConfirm: () =>
        deleteTopic.mutate(node.id, {
          onSuccess: () => notifications.show({ color: 'green', message: 'Тема удалена' }),
          onError,
        }),
    });

  const confirmDeleteMaterial = (item: MaterialShort) =>
    modals.openConfirmModal({
      title: 'Удалить материал',
      children: (
        <Text size="sm">
          Удалить материал «{item.title}»?
          {item.files_count > 0 && ` Вместе с ним удалятся файлы: ${item.files_count}.`} Действие нельзя отменить.
        </Text>
      ),
      labels: { confirm: 'Удалить', cancel: 'Отмена' },
      confirmProps: { color: 'red' },
      onConfirm: () =>
        deleteMaterial.mutate(item.id, {
          onSuccess: () => notifications.show({ color: 'green', message: 'Материал удалён' }),
          onError,
        }),
    });

  const deleteTarget = (target: RowTarget) => {
    if (target.kind === 'topic') confirmDeleteTopic(target.item);
    else confirmDeleteMaterial(target.item);
  };

  const rowHandlers = (target: RowTarget) => ({
    onClick: () => openTarget(target),
    onKeyDown: (event: KeyboardEvent) => {
      if (event.key === 'Enter') openTarget(target);
    },
    onContextMenu: canEdit
      ? (event: MouseEvent) => {
          event.preventDefault();
          setMenu({ ...target, x: event.clientX, y: event.clientY });
        }
      : undefined,
  });

  const rowActions = (target: RowTarget) =>
    canEdit && (
      <Group gap={2} wrap="nowrap" justify="flex-end" onClick={(event) => event.stopPropagation()}>
        <ActionIcon
          variant="subtle"
          color="gray"
          aria-label="Выше"
          title="Выше"
          disabled={target.index === 0}
          onClick={() => moveTarget(target, 'up')}
        >
          <ArrowUpIcon />
        </ActionIcon>
        <ActionIcon
          variant="subtle"
          color="gray"
          aria-label="Ниже"
          title="Ниже"
          disabled={target.index === target.total - 1}
          onClick={() => moveTarget(target, 'down')}
        >
          <ArrowDownIcon />
        </ActionIcon>
        <ActionIcon
          variant="subtle"
          color="gray"
          aria-label="Действия"
          title="Действия"
          onClick={(event) => {
            const rect = event.currentTarget.getBoundingClientRect();
            setMenu({ ...target, x: rect.left, y: rect.bottom });
          }}
        >
          <DotsIcon />
        </ActionIcon>
      </Group>
    );

  const topicRow = (node: TopicNode, index: number) => {
    const target: RowTarget = { kind: 'topic', item: node, index, total: topics.length };
    const details = topicDetails(node);
    return (
      <tr key={`t${node.id}`} className="explorer__row" tabIndex={0} {...rowHandlers(target)}>
        <td className="explorer__name">
          <span className="explorer__icon explorer__icon--folder">
            <FolderIcon />
          </span>
          <span className="explorer__title">{node.title}</span>
          <span className="explorer__sub">{details}</span>
        </td>
        <td className="explorer__details">{details}</td>
        <td className="explorer__date" />
        {canEdit && <td className="explorer__actions">{rowActions(target)}</td>}
      </tr>
    );
  };

  const materialRow = (item: MaterialShort, index: number) => {
    const target: RowTarget = { kind: 'material', item, index, total: materials.length };
    const files = item.files_count > 0 ? `${item.files_count} ${plural(item.files_count, FILE_FORMS)}` : '';
    const draft = !item.is_published && (
      <Badge variant="light" color="gray" size="sm" ml={8}>
        Черновик
      </Badge>
    );
    return (
      <tr
        key={`m${item.id}`}
        className={`explorer__row${item.is_published ? '' : ' explorer__row--draft'}`}
        tabIndex={0}
        {...rowHandlers(target)}
      >
        <td className="explorer__name">
          <span className="explorer__icon">
            <FileIcon />
          </span>
          <span className="explorer__title">{item.title}</span>
          {draft}
          <span className="explorer__sub">{[files, fmtDate(item.updated_at)].filter(Boolean).join(' · ')}</span>
        </td>
        <td className="explorer__details">{files}</td>
        <td className="explorer__date">{fmtDate(item.updated_at)}</td>
        {canEdit && <td className="explorer__actions">{rowActions(target)}</td>}
      </tr>
    );
  };

  const emptyText = () => {
    if (!canEdit) return 'Материалов пока нет';
    return topicId === null ? 'Тем пока нет. Создайте первую тему.' : 'Тема пуста. Создайте подтему или материал.';
  };
  const empty = loaded && topics.length === 0 && materials.length === 0;
  const columns = canEdit ? 4 : 3;

  return (
    <Stack gap="sm">
      <Group justify="space-between" align="center" wrap="wrap" gap="sm">
        <TheoryCrumbs items={topic.data?.crumbs ?? []} />
        <TheorySearch />
      </Group>
      {canEdit && (
        <Group gap="xs">
          <Button variant="default" size="xs" onClick={() => openDialog({ kind: 'topic' })}>
            Создать тему
          </Button>
          {topicId !== null && topic.isSuccess && (
            <Button size="xs" onClick={() => openDialog({ kind: 'material' })}>
              Создать материал
            </Button>
          )}
        </Group>
      )}
      <Group align="flex-start" gap="md" wrap="nowrap">
        <Box w={260} visibleFrom="md" style={{ flexShrink: 0 }}>
          <Card className="data-card" p="xs">
            <TopicTree nodes={tree.data ?? []} activeId={topicId} countOf={countOf} />
          </Card>
        </Box>
        <Card className="data-card explorer" p={0} style={{ flex: 1, minWidth: 0 }}>
          {topicId !== null && topic.isError ? (
            <Text c="dimmed" p="md">
              {topic.error.message}
            </Text>
          ) : (
            <table className="explorer__table">
              <thead>
                <tr>
                  <th className="explorer__name">Название</th>
                  <th className="explorer__details">Сведения</th>
                  <th className="explorer__date">Изменено</th>
                  {canEdit && <th className="explorer__actions" />}
                </tr>
              </thead>
              <tbody>
                {topicId !== null && (
                  <tr
                    className="explorer__row explorer__row--up"
                    tabIndex={0}
                    onClick={() => navigate(parentPath)}
                    onKeyDown={(event) => event.key === 'Enter' && navigate(parentPath)}
                  >
                    <td className="explorer__name">
                      <span className="explorer__icon">
                        <UpIcon />
                      </span>
                      <span className="explorer__title">Наверх</span>
                    </td>
                    <td className="explorer__details" />
                    <td className="explorer__date" />
                    {canEdit && <td className="explorer__actions" />}
                  </tr>
                )}
                {!loaded && (
                  <tr>
                    <td colSpan={columns} className="explorer__empty">
                      <Loader size="sm" />
                    </td>
                  </tr>
                )}
                {topics.map(topicRow)}
                {materials.map(materialRow)}
                {empty && (
                  <tr>
                    <td colSpan={columns} className="explorer__empty">
                      {emptyText()}
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          )}
        </Card>
      </Group>

      <TheoryRowMenu
        anchor={menu}
        onClose={() => setMenu(null)}
        onOpen={openTarget}
        onRename={(node) => openDialog({ kind: 'rename', id: node.id, initial: node.title })}
        onEdit={(item) => navigate(`/theory/materials/${item.id}/edit`)}
        onDelete={deleteTarget}
      />
      <Modal opened={dialog !== null} onClose={() => setDialog(null)} title={dialog ? DIALOG_TITLES[dialog.kind] : ''}>
        <form
          onSubmit={(event) => {
            event.preventDefault();
            submitDialog();
          }}
        >
          <TextInput
            label="Название"
            value={name}
            onChange={(event) => setName(event.currentTarget.value)}
            data-autofocus
            maxLength={200}
            required
          />
          <Group justify="flex-end" mt="md">
            <Button type="submit" loading={dialogBusy} disabled={!name.trim()}>
              {dialog?.kind === 'rename' ? 'Сохранить' : 'Создать'}
            </Button>
          </Group>
        </form>
      </Modal>
    </Stack>
  );
}
