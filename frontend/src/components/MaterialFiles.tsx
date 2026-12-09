import { ActionIcon, Anchor, Button, FileButton, Group, Stack, Text } from '@mantine/core';
import type { ReactNode } from 'react';

import { fileUrl } from '../api/files';
import type { FileInfo } from '../api/types';
import { fmtSize } from '../lib/format';

interface Props {
  files: FileInfo[];
  uploading?: boolean;
  deletingId?: number;
  onUpload?: (file: File) => void;
  onDelete?: (file: FileInfo) => void;
  fileAction?: (file: FileInfo) => ReactNode;
}

export function MaterialFiles({ files, uploading = false, deletingId, onUpload, onDelete, fileAction }: Props) {
  return (
    <Stack gap="xs">
      {files.length === 0 && (
        <Text size="sm" c="dimmed">
          Файлов нет
        </Text>
      )}
      {files.map((file) => (
        <Group key={file.id} justify="space-between" wrap="wrap" gap="xs">
          <Anchor
            href={fileUrl(file.id)}
            download={file.original_name}
            lineClamp={1}
            style={{ flex: '1 1 160px', minWidth: 0 }}
          >
            {file.original_name}
          </Anchor>
          <Group gap="xs" wrap="nowrap">
            <Text size="xs" c="dimmed" style={{ whiteSpace: 'nowrap' }}>
              {fmtSize(file.size)}
            </Text>
            {fileAction?.(file)}
            {onDelete && (
              <ActionIcon
                variant="subtle"
                color="red"
                aria-label={`Удалить ${file.original_name}`}
                loading={deletingId === file.id}
                onClick={() => onDelete(file)}
              >
                ✕
              </ActionIcon>
            )}
          </Group>
        </Group>
      ))}
      {onUpload && (
        <Group>
          <FileButton onChange={(file) => file && onUpload(file)}>
            {(props) => (
              <Button {...props} variant="default" size="xs" loading={uploading}>
                Прикрепить файл
              </Button>
            )}
          </FileButton>
          <Text size="xs" c="dimmed">
            До 50 МБ
          </Text>
        </Group>
      )}
    </Stack>
  );
}
