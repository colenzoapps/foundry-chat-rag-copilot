/**
 * file_search answers embed citation markers as private-use Unicode spans
 * ( … ). Citations are shown separately, so hide the markers,
 * including one that is only partially streamed so far.
 */
export function cleanAnswer(text: string): string {
  return text.replace(/[^]*/g, '').replace(/[^]*$/, '')
}
