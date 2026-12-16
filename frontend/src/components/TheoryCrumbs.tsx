import { Link } from 'react-router-dom';

import type { Crumb } from '../api/types';

export function TheoryCrumbs({ items, lastIsLink = false }: { items: Crumb[]; lastIsLink?: boolean }) {
  const segments = [{ id: null as number | null, title: 'Теория' }, ...items];
  return (
    <nav className="address-bar" aria-label="Путь">
      {segments.map((segment, index) => {
        const last = index === segments.length - 1;
        const to = segment.id === null ? '/theory' : `/theory/topics/${segment.id}`;
        return (
          <span key={segment.id ?? 'root'} className="address-bar__segment">
            {index > 0 && <span className="address-bar__sep">/</span>}
            {last && !lastIsLink ? (
              <span className="address-bar__current">{segment.title}</span>
            ) : (
              <Link to={to} className="address-bar__link">
                {segment.title}
              </Link>
            )}
          </span>
        );
      })}
    </nav>
  );
}
