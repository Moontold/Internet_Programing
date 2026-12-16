import {
  Box,
  Button,
  Card,
  Group,
  SegmentedControl,
  Stack,
  Switch,
  Text,
  TextInput,
  Textarea,
  Title,
} from '@mantine/core';
import { useMediaQuery } from '@mantine/hooks';
import { modals } from '@mantine/modals';
import { notifications } from '@mantine/notifications';
import { useEffect, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';

import { fileUrl } from '../../../api/files';
import { useDeleteMaterialFile, useMaterial, useUpdateMaterial, useUploadMaterialFile } from '../../../api/theory';
import type { FileInfo } from '../../../api/types';
import { MarkdownCheatSheet } from '../../../components/MarkdownCheatSheet';
import { MarkdownView } from '../../../components/MarkdownView';
import { MaterialFiles } from '../../../components/MaterialFiles';
import { TheoryCrumbs } from '../../../components/TheoryCrumbs';
import { MAX_UPLOAD_BYTES } from '../../../lib/format';

const MONOSPACE = 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace';

export function MaterialEditPage() {
  const materialId = Number(useParams().materialId);
  const navigate = useNavigate();
  const material = useMaterial(materialId);
  const update = useUpdateMaterial();
  const upload = useUploadMaterialFile(materialId);
  const removeFile = useDeleteMaterialFile(materialId);
  const narrow = useMediaQuery('(max-width: 62em)');

  const [title, setTitle] = useState('');
  const [body, setBody] = useState('');
  const [published, setPublished] = useState(false);
  const [loadedId, setLoadedId] = useState<number | null>(null);
  const [mobileTab, setMobileTab] = useState<'text' | 'preview'>('text');
  const textarea = useRef<HTMLTextAreaElement>(null);
  const onError = (error: Error) => notifications.show({ color: 'red', message: error.message });

  if (material.data && loadedId !== material.data.id) {
    setLoadedId(material.data.id);
    setTitle(material.data.title);
    setBody(material.data.body_md);
    setPublished(material.data.is_published);
  }
  const dirty =
    !!material.data &&
    (title !== material.data.title || body !== material.data.body_md || published !== material.data.is_published);

  useEffect(() => {
    if (!dirty) return;
    const guard = (event: BeforeUnloadEvent) => {
      event.preventDefault();
      event.returnValue = '';
    };
    window.addEventListener('beforeunload', guard);
    return () => window.removeEventListener('beforeunload', guard);
  }, [dirty]);

  if (material.isError) return <Text c="dimmed">{material.error.message}</Text>;
  if (!material.data) return null;
  const data = material.data;
  const materialPage = `/theory/materials/${data.id}`;

  const save = () =>
    update.mutate(
      { id: data.id, data: { title: title.trim(), body_md: body, is_published: published } },
      {
        onSuccess: (saved) => {
          setTitle(saved.title);
          setBody(saved.body_md);
          setPublished(saved.is_published);
          notifications.show({ color: 'green', message: 'Сохранено' });
        },
        onError,
      },
    );

  const leave = () => {
    if (!dirty) {
      navigate(materialPage);
      return;
    }
    modals.openConfirmModal({
      title: 'Уйти без сохранения?',
      children: <Text size="sm">Изменения в названии, тексте и публикации не сохранены.</Text>,
      labels: { confirm: 'Уйти', cancel: 'Остаться' },
      confirmProps: { color: 'red' },
      onConfirm: () => navigate(materialPage),
    });
  };

  const uploadFile = (file: File) => {
    if (file.size > MAX_UPLOAD_BYTES) {
      onError(new Error('Файл больше 50 МБ'));
      return;
    }
    upload.mutate(file, { onError });
  };

  const confirmDeleteFile = (file: FileInfo) =>
    modals.openConfirmModal({
      title: 'Удалить файл',
      children: <Text size="sm">Удалить файл «{file.original_name}»? Ссылки на него в тексте перестанут работать.</Text>,
      labels: { confirm: 'Удалить', cancel: 'Отмена' },
      confirmProps: { color: 'red' },
      onConfirm: () => removeFile.mutate(file.id, { onError }),
    });

  const insertImage = (file: FileInfo) => {
    const snippet = `![${file.original_name}](${fileUrl(file.id, true)})`;
    const element = textarea.current;
    if (!element) {
      setBody((prev) => `${prev}\n${snippet}\n`);
      return;
    }
    const start = element.selectionStart ?? body.length;
    const end = element.selectionEnd ?? body.length;
    setBody(`${body.slice(0, start)}${snippet}${body.slice(end)}`);
    requestAnimationFrame(() => {
      element.focus();
      element.setSelectionRange(start + snippet.length, start + snippet.length);
    });
  };

  const editor = (
    <Textarea
      ref={textarea}
      label="Текст (Markdown)"
      value={body}
      onChange={(event) => setBody(event.currentTarget.value)}
      autosize
      minRows={18}
      styles={{ input: { fontFamily: MONOSPACE, fontSize: '0.9rem' } }}
    />
  );
  const preview = (
    <Stack gap={4} h="100%">
      <Text size="sm" fw={500}>
        Предпросмотр
      </Text>
      <Card style={{ flex: 1 }}>
        {body.trim() ? <MarkdownView source={body} /> : <Text c="dimmed">Предпросмотр появится здесь</Text>}
      </Card>
    </Stack>
  );

  return (
    <Stack gap="md">
      <TheoryCrumbs items={data.crumbs} lastIsLink />
      <Group justify="space-between" align="center">
        <Title order={2}>Редактирование материала</Title>
        <Group gap="xs">
          <Button variant="default" onClick={leave}>
            {dirty ? 'Отменить' : 'К материалу'}
          </Button>
          <Button loading={update.isPending} disabled={!title.trim() || !dirty} onClick={save}>
            Сохранить
          </Button>
        </Group>
      </Group>
      <Group align="flex-end" gap="lg">
        <TextInput
          label="Название"
          value={title}
          onChange={(event) => setTitle(event.currentTarget.value)}
          maxLength={200}
          required
          w={560}
          maw="100%"
        />
        <Switch
          label="Опубликован"
          description={published ? 'Видят ученики и родители' : 'Черновик: видите только вы'}
          checked={published}
          onChange={(event) => setPublished(event.currentTarget.checked)}
          mb={4}
        />
      </Group>
      {narrow ? (
        <Stack gap="xs">
          <SegmentedControl
            value={mobileTab}
            onChange={(value) => setMobileTab(value as 'text' | 'preview')}
            data={[
              { value: 'text', label: 'Текст' },
              { value: 'preview', label: 'Предпросмотр' },
            ]}
          />
          {mobileTab === 'text' ? editor : preview}
        </Stack>
      ) : (
        <Group align="stretch" grow wrap="nowrap">
          <Box>{editor}</Box>
          <Box>{preview}</Box>
        </Group>
      )}
      <MarkdownCheatSheet />
      <Card>
        <Title order={4} mb="xs">
          Файлы
        </Title>
        <MaterialFiles
          files={data.files}
          uploading={upload.isPending}
          deletingId={removeFile.isPending ? removeFile.variables : undefined}
          onUpload={uploadFile}
          onDelete={confirmDeleteFile}
          fileAction={(file) =>
            file.mime.startsWith('image/') ? (
              <Button size="compact-xs" variant="subtle" onClick={() => insertImage(file)}>
                Вставить в текст
              </Button>
            ) : null
          }
        />
      </Card>
    </Stack>
  );
}
