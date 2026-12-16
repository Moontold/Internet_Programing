import { Code, Collapse, Stack, Table, Text, UnstyledButton } from '@mantine/core';
import { useState } from 'react';

const SAMPLES: Array<[string, string]> = [
  ['Заголовок', '## Название раздела'],
  ['Жирный', '**важно**'],
  ['Курсив', '*термин*'],
  ['Зачёркнутый', '~~неверно~~'],
  ['Список', '- пункт\n- пункт'],
  ['Нумерованный', '1. шаг\n2. шаг'],
  ['Список задач', '- [x] сделано\n- [ ] осталось'],
  ['Ссылка', '[текст](https://example.com)'],
  ['Картинка из файла', '![подпись](/api/files/12?inline=1)'],
  ['Код', '`x = (-b ± √D) / 2a`'],
  ['Таблица', '| a | b |\n|---|---|\n| 1 | 2 |'],
  ['Цитата', '> Определение'],
];

export function MarkdownCheatSheet() {
  const [open, setOpen] = useState(false);
  return (
    <Stack gap={4}>
      <UnstyledButton onClick={() => setOpen((value) => !value)} aria-expanded={open}>
        <Text size="sm" c="dimmed">
          {open ? '▾' : '▸'} Шпаргалка по разметке
        </Text>
      </UnstyledButton>
      <Collapse in={open}>
        <Table verticalSpacing={4} fz="sm" maw={560}>
          <Table.Tbody>
            {SAMPLES.map(([label, sample]) => (
              <Table.Tr key={label}>
                <Table.Td w={150}>{label}</Table.Td>
                <Table.Td>
                  <Code block>{sample}</Code>
                </Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
        <Text size="xs" c="dimmed" mt={4}>
          Картинку из прикреплённых файлов удобнее вставить кнопкой «Вставить в текст» рядом с файлом.
        </Text>
      </Collapse>
    </Stack>
  );
}
