export interface ResultDiagnostics {
  actual?: unknown;
  error?: string | null;
  stdout?: string | null;
  changed_files?: string[] | null;
}

export interface DiagnosticSection {
  label: string;
  value: string;
  tone: 'error' | 'neutral';
}

export function resultValueText(value: unknown): string {
  if (typeof value === 'string') return value;
  if (value === undefined) return '';
  return JSON.stringify(value, null, 2) ?? '';
}

function normalizeText(value: unknown): string | null {
  const trimmed = typeof value === 'string' ? value.trim() : '';
  return trimmed ? trimmed : null;
}

function firstMeaningfulLine(value: string): string {
  const lines = value
    .split('\n')
    .map(line => line.trim())
    .filter(Boolean);

  const priorityLine = lines.find(
    line =>
      line.startsWith('FAILED ')
      || line.startsWith('ERROR ')
      || line.startsWith('E   ')
      || line.includes('AssertionError'),
  );
  if (priorityLine) {
    return priorityLine;
  }

  const meaningfulLine = lines.find(
    line => !/^[.=FsxX%[\]\s-]+$/.test(line),
  );
  return meaningfulLine || lines[0] || value;
}

export function failurePreview(diagnostics: ResultDiagnostics): string | null {
  const stderr = normalizeText(diagnostics.error);
  if (stderr) {
    return firstMeaningfulLine(stderr);
  }

  const stdout = normalizeText(diagnostics.stdout);
  if (stdout) {
    return firstMeaningfulLine(stdout);
  }

  return normalizeText(resultValueText(diagnostics.actual));
}

export function diagnosticSections(
  diagnostics: ResultDiagnostics,
): DiagnosticSection[] {
  const sections: DiagnosticSection[] = [];
  const stderr = normalizeText(diagnostics.error);
  const stdout = normalizeText(diagnostics.stdout);
  const changedFiles = (diagnostics.changed_files || []).filter(Boolean);

  if (stderr) {
    sections.push({ label: 'Stderr', value: stderr, tone: 'error' });
  }

  if (stdout) {
    sections.push({
      label: stderr ? 'Stdout' : 'Output',
      value: stdout,
      tone: stderr ? 'neutral' : 'error',
    });
  }

  if (changedFiles.length > 0) {
    sections.push({
      label: 'Changed files',
      value: changedFiles.join('\n'),
      tone: 'neutral',
    });
  }

  return sections;
}
