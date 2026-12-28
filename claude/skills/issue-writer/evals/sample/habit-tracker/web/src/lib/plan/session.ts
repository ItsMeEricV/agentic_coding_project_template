export type Session = {
  id: string;
  title: string;
  kind: 'live' | 'recorded';
  startsAt: Date;
  /** Set by the coach; a live session may not have one yet. */
  videoCallUrl: string | null;
};

export function formatSessionDate(startsAt: Date, timeZone: string) {
  return new Intl.DateTimeFormat('en-US', { dateStyle: 'medium', timeZone }).format(startsAt);
}

export function formatSessionTime(startsAt: Date, timeZone: string) {
  return new Intl.DateTimeFormat('en-US', { timeStyle: 'short', timeZone }).format(startsAt);
}
