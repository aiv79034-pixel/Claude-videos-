// Word-timing lookups. Every story time comes from the locked narration (voice/words.json).
import WORDS from '../../voice/words.json';
import LINES from '../../voice/lines.json';

export const DURATION = LINES.duration;
export const lineStart = (i) => LINES.lines[i].start;
export const lineEnd = (i) => LINES.lines[i].end;
// C(line, word, n=1): start time of the n-th occurrence of word in that line
export function C(line, word, n = 1) {
  let k = 0;
  for (const w of WORDS) if (w.line === line && w.w === word && ++k === n) return w.start;
  console.warn('cue missing', line, word); return lineStart(line);
}
export const E = (line, word, n = 1) => { let k = 0; for (const w of WORDS) if (w.line === line && w.w === word && ++k === n) return w.end; return lineEnd(line); };
