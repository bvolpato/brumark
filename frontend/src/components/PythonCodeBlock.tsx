import type { CSSProperties } from 'react';
import { PrismLight as SyntaxHighlighter } from 'react-syntax-highlighter';
import python from 'react-syntax-highlighter/dist/esm/languages/prism/python';
import { oneDark, vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism';

SyntaxHighlighter.registerLanguage('python', python);

const THEMES = {
  oneDark,
  vscDarkPlus,
} as const;

interface PythonCodeBlockProps {
  children: string;
  theme?: keyof typeof THEMES;
  customStyle?: CSSProperties;
  codeTagProps?: { style?: CSSProperties };
  showLineNumbers?: boolean;
  wrapLines?: boolean;
}

export function PythonCodeBlock({
  children,
  theme = 'oneDark',
  customStyle,
  codeTagProps,
  showLineNumbers = false,
  wrapLines = false,
}: PythonCodeBlockProps) {
  return (
    <SyntaxHighlighter
      language="python"
      style={THEMES[theme]}
      customStyle={customStyle}
      codeTagProps={codeTagProps}
      showLineNumbers={showLineNumbers}
      wrapLines={wrapLines}
    >
      {children}
    </SyntaxHighlighter>
  );
}
