const COLORS = [
  '#1d4ed8', '#f59e0b', '#0f766e', '#db2777', '#4d7c0f', '#d946ef',
  '#b91c1c', '#10b981', '#a16207', '#06b6d4', '#64748b', '#7c3aed',
];

export function modelColors(names: string[]): Map<string, string> {
  return new Map([...new Set(names)].sort().map((name, index) => [
    name,
    COLORS[index] ?? `hsl(${((index - COLORS.length) * 137.508) % 360} 70% 45%)`,
  ]));
}
