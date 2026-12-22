export function parseAnswerList(response: string | null): string[] | null {
  if (!response) {
    return null;
  }

  try {
    const parsed = JSON.parse(response);
    if (
      typeof parsed === 'object' &&
      parsed !== null &&
      Array.isArray(parsed.answers)
    ) {
      return parsed.answers.map((answer: unknown) =>
        typeof answer === 'string' ? answer : JSON.stringify(answer),
      );
    }
  } catch {
    return null;
  }

  return null;
}
