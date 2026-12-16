import ReactMarkdown, { type Components } from 'react-markdown';
import { Link } from 'react-router-dom';
import remarkGfm from 'remark-gfm';

interface MarkdownNode {
  type: string;
  children?: MarkdownNode[];
}

function turnRawHtmlIntoText(node: MarkdownNode) {
  if (node.type === 'html') node.type = 'text';
  node.children?.forEach(turnRawHtmlIntoText);
}

const remarkRawHtmlAsText = () => turnRawHtmlIntoText;

const isExternal = (href: string) => /^(https?:)?\/\//i.test(href);
const isSitePage = (href: string) => href.startsWith('/') && !href.startsWith('/api/');

const components: Components = {
  a: ({ href = '', children }) => {
    if (isExternal(href))
      return (
        <a href={href} target="_blank" rel="noopener noreferrer">
          {children}
        </a>
      );
    if (isSitePage(href)) return <Link to={href}>{children}</Link>;
    return <a href={href}>{children}</a>;
  },
  img: ({ src, alt }) => <img src={src} alt={alt ?? ''} loading="lazy" />,
};

export function MarkdownView({ source }: { source: string }) {
  return (
    <div className="markdown-body">
      <ReactMarkdown remarkPlugins={[remarkGfm, remarkRawHtmlAsText]} components={components}>
        {source}
      </ReactMarkdown>
    </div>
  );
}
