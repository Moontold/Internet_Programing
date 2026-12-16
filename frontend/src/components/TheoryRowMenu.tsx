import { Menu } from '@mantine/core';

import type { MaterialShort, TopicNode } from '../api/types';

export type RowTarget =
  | { kind: 'topic'; item: TopicNode; index: number; total: number }
  | { kind: 'material'; item: MaterialShort; index: number; total: number };

export type MenuAnchor = RowTarget & { x: number; y: number };

interface Props {
  anchor: MenuAnchor | null;
  onClose: () => void;
  onOpen: (target: RowTarget) => void;
  onRename: (topic: TopicNode) => void;
  onEdit: (material: MaterialShort) => void;
  onDelete: (target: RowTarget) => void;
}

export function TheoryRowMenu({ anchor, onClose, onOpen, onRename, onEdit, onDelete }: Props) {
  return (
    <Menu opened={anchor !== null} onClose={onClose} position="bottom-start" offset={2} shadow="md" withinPortal>
      <Menu.Target>
        <div
          style={{ position: 'fixed', left: anchor?.x ?? 0, top: anchor?.y ?? 0, width: 1, height: 1, pointerEvents: 'none' }}
        />
      </Menu.Target>
      {anchor && (
        <Menu.Dropdown>
          <Menu.Label>{anchor.item.title}</Menu.Label>
          <Menu.Item onClick={() => onOpen(anchor)}>Открыть</Menu.Item>
          {anchor.kind === 'topic' ? (
            <Menu.Item onClick={() => onRename(anchor.item)}>Переименовать</Menu.Item>
          ) : (
            <Menu.Item onClick={() => onEdit(anchor.item)}>Редактировать</Menu.Item>
          )}
          <Menu.Divider />
          <Menu.Item color="red" onClick={() => onDelete(anchor)}>
            Удалить
          </Menu.Item>
        </Menu.Dropdown>
      )}
    </Menu>
  );
}
