export type ScoreTone = 'green' | 'yellow' | 'red';

export const GREEN_SCORE_MIN = 70;
export const YELLOW_SCORE_MIN = 50;

export function scoreTone(score: number): ScoreTone {
  if (score >= GREEN_SCORE_MIN) return 'green';
  if (score >= YELLOW_SCORE_MIN) return 'yellow';
  return 'red';
}

export function normalizedScoreTone(score: number): ScoreTone {
  return scoreTone(score * 100);
}

const textClasses: Record<ScoreTone, string> = {
  green: 'text-green-400',
  yellow: 'text-yellow-400',
  red: 'text-red-400',
};

const fillClasses: Record<ScoreTone, string> = {
  green: 'bg-green-500',
  yellow: 'bg-yellow-500',
  red: 'bg-red-500',
};

const gradientClasses: Record<ScoreTone, string> = {
  green: 'from-emerald-500 to-emerald-400',
  yellow: 'from-amber-500 to-yellow-400',
  red: 'from-rose-500 to-red-400',
};

const badgeClasses: Record<ScoreTone, string> = {
  green: 'badge-success',
  yellow: 'badge-warning',
  red: 'badge-error',
};

export function scoreTextClass(score: number): string {
  return textClasses[scoreTone(score)];
}

export function normalizedScoreTextClass(score: number): string {
  return textClasses[normalizedScoreTone(score)];
}

export function scoreFillClass(score: number): string {
  return fillClasses[scoreTone(score)];
}

export function scoreGradientClass(score: number): string {
  return gradientClasses[scoreTone(score)];
}

export function scoreBadgeClass(score: number): string {
  return badgeClasses[scoreTone(score)];
}
