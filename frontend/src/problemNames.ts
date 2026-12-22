import names from './problemNames.json';

const displayNames: Record<string, string> = names;

export function displayProblemName(name: string): string {
  return displayNames[name] ?? name.replace(/^d\d{3}:\s*/, '');
}
