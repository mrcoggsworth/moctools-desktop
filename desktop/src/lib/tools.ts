import { Braces, Fingerprint, KeyRound, ScanLine, Binary } from 'lucide-react';
import type { LucideIcon } from 'lucide-react';

export type ToolId = 'base64' | 'hash-generator' | 'jwt-decoder' | 'password-generator' | 'regex-tester';
export interface ToolDefinition {
  id: ToolId;
  name: string;
  shortName: string;
  description: string;
  category: 'Security' | 'Developer';
  color: string;
  icon: LucideIcon;
  tags: string[];
  action: string;
  help: string;
}

export const tools: ToolDefinition[] = [
  { id: 'base64', name: 'Base64', shortName: 'Base64', description: 'Encode and decode text with standard or URL-safe Base64.', category: 'Security', color: 'green', icon: Binary, tags: ['Encode', 'Decode', 'URL-safe'], action: 'Convert text', help: 'UTF-8 text · Missing padding is handled · 1 MiB input limit' },
  { id: 'hash-generator', name: 'Hash Generator', shortName: 'Hashes', description: 'Generate digests and compare fingerprints across five algorithms.', category: 'Security', color: 'purple', icon: Fingerprint, tags: ['SHA-256', 'HMAC', 'BLAKE2b'], action: 'Generate hashes', help: 'UTF-8 input · MD5 and SHA-1 included for analysis compatibility' },
  { id: 'jwt-decoder', name: 'JWT Decoder', shortName: 'JWT decoder', description: 'Inspect token headers, claims, and expiration at a glance.', category: 'Security', color: 'orange', icon: ScanLine, tags: ['Claims', 'Expiration', 'JSON'], action: 'Inspect token', help: 'Decode and inspect only · Signatures are not verified' },
  { id: 'password-generator', name: 'Password Generator', shortName: 'Passwords', description: 'Create random passwords with control over length and character sets.', category: 'Security', color: 'yellow', icon: KeyRound, tags: ['Random', 'Customizable', 'Batch'], action: 'Generate passwords', help: 'OS randomness · Every selected character set is represented' },
  { id: 'regex-tester', name: 'Regex Tester', shortName: 'Regex tester', description: 'Find patterns, highlight matches, and explore capture groups.', category: 'Developer', color: 'blue', icon: Braces, tags: ['Highlighting', 'Groups', 'Flags'], action: 'Test expression', help: 'Rust regex syntax · No lookaround or backreferences · First 1,000 matches' },
];

export const toolById = Object.fromEntries(tools.map(t => [t.id, t])) as Record<ToolId, ToolDefinition>;
export const themes = [
  ['midnight', 'Midnight', '#818cf8'], ['ember', 'Ember', '#f97316'],
  ['terminal', 'Terminal', '#4ade80'], ['arctic', 'Arctic', '#0ea5e9'],
  ['rose', 'Rose', '#f43f5e'], ['dracula', 'Dracula', '#bd93f9'],
  ['abyss', 'Abyss', '#38bdf8'], ['cyberpunk', 'Cyberpunk', '#e879f9'],
  ['forest', 'Forest', '#34d399'], ['sand', 'Sand', '#b77934'],
] as const;

export interface Draft {
  text: string;
  mode: 'encode' | 'decode';
  variant: 'standard' | 'urlsafe';
  hmac_key: string;
  token: string;
  pattern: string;
  flags: string[];
  length: number;
  count: number;
  use_upper: boolean;
  use_lower: boolean;
  use_digits: boolean;
  use_symbols: boolean;
  exclude_ambiguous: boolean;
}

export function emptyDraft(): Draft {
  return { text: '', mode: 'encode', variant: 'standard', hmac_key: '', token: '', pattern: '', flags: [], length: 20, count: 1, use_upper: true, use_lower: true, use_digits: true, use_symbols: true, exclude_ambiguous: false };
}

export interface Base64Output { result: string; mode: string; variant: string }
export interface HashOutput { hashes: Record<string, string>; keyed: boolean }
export interface JwtOutput { header: Record<string, unknown>; payload: Record<string, unknown>; signature: string; time_claims: Record<string, { value: number; utc: string | null }>; status: string; signature_verified: false }
export interface PasswordOutput { passwords: string[]; charset_size: number; length: number }
export interface RegexMatch { match: string; start: number; end: number; groups: (string | null)[]; named: Record<string, string | null> }
export interface RegexOutput { matches: RegexMatch[]; match_count: number; truncated: boolean; is_full_match: boolean; engine: string }
export type ToolOutput = Base64Output | HashOutput | JwtOutput | PasswordOutput | RegexOutput;
export interface Execution { output: ToolOutput; durationMs: number; warning: string | null }
export interface ToolSession { draft: Draft; execution: Execution | null; resultText: string; error: string; running: boolean; changed: boolean; inputAtRun: string }

export const createSessions = () => Object.fromEntries(tools.map(t => [t.id, { draft: emptyDraft(), execution: null, resultText: '', error: '', running: false, changed: false, inputAtRun: '' }])) as Record<ToolId, ToolSession>;

// Keep command inputs explicit: unrelated draft fields never cross the native bridge.
export function toolInput(id: ToolId, draft: Draft) {
  switch (id) {
    case 'base64': return { text: draft.text, mode: draft.mode, variant: draft.variant };
    case 'hash-generator': return { text: draft.text, hmac_key: draft.hmac_key };
    case 'jwt-decoder': return { token: draft.token };
    case 'regex-tester': return { text: draft.text, pattern: draft.pattern, flags: draft.flags };
    case 'password-generator': return { length: draft.length, count: draft.count, use_upper: draft.use_upper, use_lower: draft.use_lower, use_digits: draft.use_digits, use_symbols: draft.use_symbols, exclude_ambiguous: draft.exclude_ambiguous };
  }
}

export function resultText(output: ToolOutput): string {
  if ('result' in output) return output.result;
  if ('hashes' in output) return Object.entries(output.hashes).map(([name, digest]) => `${name}\t${digest}`).join('\n');
  if ('passwords' in output) return output.passwords.join('\n');
  return JSON.stringify(output, null, 2);
}

export const sampleJwt = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJkZW1vLWFuYWx5c3QiLCJuYW1lIjoiU2FtcGxlIHRva2VuIiwiZXhwIjoxODkzNDU2MDAwLCJpYXQiOjE3MzU2ODk2MDB9.example-signature';

export function sampleDraft(id: ToolId, current: Draft): Draft {
  switch (id) {
    case 'base64': return { ...current, text: current.mode === 'encode' ? 'Hello, analyst.' : 'SGVsbG8sIGFuYWx5c3Qu' };
    case 'hash-generator': return { ...current, text: 'The quick brown fox jumps over the lazy dog', hmac_key: '' };
    case 'jwt-decoder': return { ...current, token: sampleJwt };
    case 'regex-tester': return { ...current, pattern: '(?P<ip>\\b(?:\\d{1,3}\\.){3}\\d{1,3}\\b)', text: '2026-11-12 connection from 192.0.2.14\n2026-11-12 connection from 198.51.100.7', flags: [] };
    case 'password-generator': return emptyDraft();
  }
}
