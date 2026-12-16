import { List, Stack, Text } from '@mantine/core';
import { modals } from '@mantine/modals';

interface PersonDeletion {
  title: string;
  subject: string;
  removedWith: string[];
  kept?: string;
  onConfirm: () => void;
}

export function confirmPersonDeletion({ title, subject, removedWith, kept, onConfirm }: PersonDeletion) {
  modals.openConfirmModal({
    title,
    children: (
      <Stack gap="xs">
        <Text size="sm">{subject} будет удалён навсегда вместе с:</Text>
        <List size="sm" spacing={4}>
          {removedWith.map((item) => (
            <List.Item key={item}>{item}</List.Item>
          ))}
        </List>
        {kept && <Text size="sm">{kept}</Text>}
        <Text size="sm" fw={600}>
          Отменить удаление нельзя.
        </Text>
      </Stack>
    ),
    labels: { confirm: 'Удалить', cancel: 'Отмена' },
    confirmProps: { color: 'red' },
    onConfirm,
  });
}
