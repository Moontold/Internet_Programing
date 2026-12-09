import { useState } from 'react';
import { NavLink } from 'react-router-dom';

import type { TopicNode } from '../api/types';
import { ChevronIcon, FolderIcon, FolderOpenIcon } from './TheoryIcons';

interface Props {
  nodes: TopicNode[];
  activeId: number | null;
  countOf: (node: TopicNode) => number;
}

function pathTo(nodes: TopicNode[], targetId: number | null, trail: number[] = []): number[] {
  if (targetId === null) return [];
  for (const node of nodes) {
    if (node.id === targetId) return [...trail, node.id];
    const found = pathTo(node.children, targetId, [...trail, node.id]);
    if (found.length) return found;
  }
  return [];
}

export function TopicTree({ nodes, activeId, countOf }: Props) {
  const [toggledByUser, setToggledByUser] = useState<Map<number, boolean>>(() => new Map());
  const openOnPath = new Set(pathTo(nodes, activeId));
  const isOpen = (id: number) => toggledByUser.get(id) ?? openOnPath.has(id);
  const toggle = (id: number) =>
    setToggledByUser((prev) => {
      const next = new Map(prev);
      next.set(id, !isOpen(id));
      return next;
    });

  const renderLevel = (items: TopicNode[]) => (
    <ul className="topic-tree">
      {items.map((node) => {
        const open = isOpen(node.id);
        return (
          <li key={node.id}>
            <NavLink to={`/theory/topics/${node.id}`} className="topic-tree__item">
              {node.children.length > 0 ? (
                <button
                  type="button"
                  className={`topic-tree__toggle${open ? ' topic-tree__toggle--open' : ''}`}
                  aria-label={open ? 'Свернуть' : 'Развернуть'}
                  onClick={(event) => {
                    event.preventDefault();
                    toggle(node.id);
                  }}
                >
                  <ChevronIcon />
                </button>
              ) : (
                <span className="topic-tree__toggle" />
              )}
              <span className="topic-tree__icon">
                {node.id === activeId || open ? <FolderOpenIcon /> : <FolderIcon />}
              </span>
              <span className="topic-tree__label">{node.title}</span>
              <span className="topic-tree__count">{countOf(node)}</span>
            </NavLink>
            {node.children.length > 0 && open && renderLevel(node.children)}
          </li>
        );
      })}
    </ul>
  );

  return (
    <ul className="topic-tree topic-tree--root">
      <li>
        <NavLink to="/theory" end className="topic-tree__item">
          <span className="topic-tree__toggle" />
          <span className="topic-tree__icon">{activeId === null ? <FolderOpenIcon /> : <FolderIcon />}</span>
          <span className="topic-tree__label">Теория</span>
        </NavLink>
        {renderLevel(nodes)}
      </li>
    </ul>
  );
}
