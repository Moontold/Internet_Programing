import { Badge, Button, Card, Group, Stack, Switch, Text, Title } from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { useNavigate, useParams } from 'react-router-dom';

import { useMaterial, useUpdateMaterial } from '../../../api/theory';
import { useAuth } from '../../../auth/AuthContext';
import { MarkdownView } from '../../../components/MarkdownView';
import { MaterialFiles } from '../../../components/MaterialFiles';
import { TheoryCrumbs } from '../../../components/TheoryCrumbs';

export function MaterialPage() {
  const materialId = Number(useParams().materialId);
  const { user } = useAuth();
  const canEdit = user?.role === 'tutor';
  const navigate = useNavigate();
  const material = useMaterial(materialId);
  const update = useUpdateMaterial();
  const onError = (error: Error) => notifications.show({ color: 'red', message: error.message });

  if (material.isError)
    return (
      <Stack gap="sm">
        <TheoryCrumbs items={[]} lastIsLink />
        <Text c="dimmed">{material.error.message}</Text>
      </Stack>
    );
  if (!material.data) return null;
  const data = material.data;

  return (
    <Stack gap="md" maw={860}>
      <TheoryCrumbs items={data.crumbs} lastIsLink />
      <Group justify="space-between" align="flex-start">
        <Group gap="sm">
          <Title order={2}>{data.title}</Title>
          {!data.is_published && (
            <Badge variant="light" color="gray">
              Черновик
            </Badge>
          )}
        </Group>
        {canEdit && (
          <Group gap="md">
            <Switch
              label="Опубликован"
              checked={data.is_published}
              disabled={update.isPending}
              onChange={(event) =>
                update.mutate({ id: data.id, data: { is_published: event.currentTarget.checked } }, { onError })
              }
            />
            <Button variant="default" onClick={() => navigate(`/theory/materials/${data.id}/edit`)}>
              Редактировать
            </Button>
          </Group>
        )}
      </Group>
      <Card>
        {data.body_md.trim() ? <MarkdownView source={data.body_md} /> : <Text c="dimmed">Текста пока нет</Text>}
      </Card>
      {data.files.length > 0 && (
        <Card>
          <Title order={4} mb="xs">
            Файлы
          </Title>
          <MaterialFiles files={data.files} />
        </Card>
      )}
    </Stack>
  );
}
