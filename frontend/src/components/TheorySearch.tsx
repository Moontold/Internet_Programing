import { Loader, Popover, Stack, Text, TextInput, UnstyledButton } from '@mantine/core';
import { useDebouncedValue } from '@mantine/hooks';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { MIN_SEARCH_LENGTH, useTheorySearch } from '../api/theory';
import type { SearchHit } from '../api/types';

export function TheorySearch() {
  const [value, setValue] = useState('');
  const [debounced] = useDebouncedValue(value, 300);
  const results = useTheorySearch(debounced);
  const navigate = useNavigate();
  const typed = value.trim();
  const tooShort = typed.length > 0 && typed.length < MIN_SEARCH_LENGTH;
  const searching = typed.length >= MIN_SEARCH_LENGTH;
  const data = searching ? results.data : undefined;
  const nothingFound = data && data.topics.length === 0 && data.materials.length === 0;

  const go = (path: string) => {
    setValue('');
    navigate(path);
  };

  const section = (title: string, hits: SearchHit[], prefix: string) =>
    hits.length > 0 && (
      <Stack gap={2}>
        <Text size="xs" c="dimmed" tt="uppercase" fw={600}>
          {title}
        </Text>
        {hits.map((hit) => (
          <UnstyledButton key={`${prefix}-${hit.id}`} className="search-hit" onClick={() => go(`${prefix}/${hit.id}`)}>
            <Text size="sm">{hit.title}</Text>
            {hit.path && (
              <Text size="xs" c="dimmed">
                {hit.path}
              </Text>
            )}
          </UnstyledButton>
        ))}
      </Stack>
    );

  return (
    <Popover opened={tooShort || searching} position="bottom-start" width="target" shadow="md" withinPortal>
      <Popover.Target>
        <TextInput
          placeholder="Поиск по темам и материалам"
          value={value}
          onChange={(event) => setValue(event.currentTarget.value)}
          onKeyDown={(event) => event.key === 'Escape' && setValue('')}
          aria-label="Поиск по теории"
          w={320}
          maw="100%"
        />
      </Popover.Target>
      <Popover.Dropdown mah={420} style={{ overflowY: 'auto' }}>
        {tooShort && (
          <Text size="sm" c="dimmed">
            Введите не меньше двух символов
          </Text>
        )}
        {searching && !data && !results.isError && <Loader size="sm" />}
        {searching && results.isError && (
          <Text size="sm" c="red">
            {results.error.message}
          </Text>
        )}
        {nothingFound && (
          <Text size="sm" c="dimmed">
            Ничего не найдено
          </Text>
        )}
        {data && !nothingFound && (
          <Stack gap="sm">
            {section('Темы', data.topics, '/theory/topics')}
            {section('Материалы', data.materials, '/theory/materials')}
          </Stack>
        )}
      </Popover.Dropdown>
    </Popover>
  );
}
