import { useState, type FormEvent } from 'react';
import { ArrowDownToLine, ArrowLeft, ArrowLeftRight, Check, ChevronRight, Copy, Eye, EyeOff, FileText, LoaderCircle, Play, RotateCcw, Sparkles, Star, TriangleAlert } from 'lucide-react';
import { toolById, type Draft, type RegexMatch, type ToolId, type ToolOutput, type ToolSession } from '../lib/tools';
import { native } from '../lib/desktop';

interface Props {
  id: ToolId;
  session: ToolSession;
  favorite: boolean;
  onBack: () => void;
  onFavorite: () => void;
  onUpdate: (patch: Partial<Draft>) => void;
  onClear: () => void;
  onSample: () => void;
  onRun: () => void;
  onCopy: (text: string) => void;
  onExport: () => void;
}

function Segment<T extends string>({ label, value, options, onChange }: { label: string; value: T; options: [T, string][]; onChange: (value: T) => void }) {
  return <div className="field"><span className="field-label">{label}</span><div className="segmented" role="group" aria-label={label}>{options.map(([id, name]) => <button key={id} type="button" aria-pressed={value === id} className={value === id ? 'selected' : ''} onClick={() => onChange(id)}>{name}</button>)}</div></div>;
}

export default function ToolWorkspace({ id, session, favorite, onBack, onFavorite, onUpdate, onClear, onSample, onRun, onCopy, onExport }: Props) {
  const tool = toolById[id];
  const Icon = tool.icon;
  const draft = session.draft;
  const [showKey, setShowKey] = useState(false);
  const ready = Boolean(session.execution) && !session.changed && !session.running;
  const submit = (event: FormEvent) => { event.preventDefault(); if (!session.running) onRun(); };
  return <div className="workspace page-enter">
    <div className="breadcrumbs"><button onClick={onBack}><ArrowLeft size={15} /> All tools</button><ChevronRight size={13} /><span>{tool.name}</span></div>
    <div className="workspace-heading"><div className={`tool-symbol ${tool.color}`}><Icon size={26} /></div><div><div className="eyebrow">{tool.category} tool</div><h1>{tool.name}</h1><p>{tool.description}</p></div><button className={`icon-button favorite-heading ${favorite ? 'is-favorite' : ''}`} aria-label={favorite ? 'Remove from favorites' : 'Add to favorites'} aria-pressed={favorite} onClick={onFavorite}><Star size={20} fill={favorite ? 'currentColor' : 'none'} /></button></div>
    <div className="workspace-toolbar"><span className="local-pill"><span className="status-dot" /> Local processing</span><div className="toolbar-actions"><button className="button subtle" onClick={onSample} disabled={session.running}><Sparkles size={14} /> Load sample</button><button className="button subtle" onClick={onClear} disabled={session.running}><RotateCcw size={14} /> Reset tool</button></div></div>
    <div className="workspace-panels">
      <form className="panel input-panel" onSubmit={submit} onKeyDown={e => { if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') { e.preventDefault(); e.currentTarget.requestSubmit(); } }}>
        <div className="panel-heading"><span><FileText size={16} /> {id === 'password-generator' ? 'Configuration' : 'Input'}</span><span className="panel-meta">{id === 'jwt-decoder' ? `${draft.token.length.toLocaleString()} chars` : id === 'password-generator' ? '8–128 characters' : `${draft.text.length.toLocaleString()} chars`}</span></div>
        <div className="panel-body input-body">
          {id === 'base64' && <><Segment label="Operation" value={draft.mode} options={[["encode", "Encode"], ["decode", "Decode"]]} onChange={mode => onUpdate({ mode })} /><Segment label="Alphabet" value={draft.variant} options={[["standard", "Standard"], ["urlsafe", "URL-safe"]]} onChange={variant => onUpdate({ variant })} /></>}
          {id === 'regex-tester' && <><label className="field"><span className="field-label">Regular expression</span><div className="pattern-field"><span>/</span><input className="mono" value={draft.pattern} onChange={e => onUpdate({ pattern: e.target.value })} placeholder="(?P<group>pattern)" spellCheck={false} autoComplete="off" /><span>/</span></div></label><div className="field"><span className="field-label">Flags</span><div className="flag-options">{[['i', 'Ignore case'], ['m', 'Multiline'], ['s', 'Dot matches newline'], ['x', 'Ignore whitespace']].map(([flag, description]) => <button key={flag} type="button" title={description} aria-label={description} aria-pressed={draft.flags.includes(flag)} className={draft.flags.includes(flag) ? 'flag selected' : 'flag'} onClick={() => onUpdate({ flags: draft.flags.includes(flag) ? draft.flags.filter(f => f !== flag) : [...draft.flags, flag] })}>{flag}</button>)}<span className="muted small">Rust regex syntax</span></div></div></>}
          {id !== 'password-generator' && <label className="field text-input-field"><span className="field-label">{id === 'jwt-decoder' ? 'JWT token' : id === 'regex-tester' ? 'Test text' : 'Input text'}</span><textarea className="mono text-input" aria-label={id === 'jwt-decoder' ? 'JWT token' : id === 'regex-tester' ? 'Test text' : 'Input text'} value={id === 'jwt-decoder' ? draft.token : draft.text} onChange={e => onUpdate(id === 'jwt-decoder' ? { token: e.target.value } : { text: e.target.value })} placeholder={id === 'jwt-decoder' ? 'Paste header.payload.signature…' : id === 'regex-tester' ? 'Paste text to search…' : 'Type or paste your text here…'} spellCheck={false} autoCapitalize="off" autoCorrect="off" autoComplete="off" /></label>}
          {id === 'hash-generator' && <label className="field"><span className="field-label">Secret key <span className="muted">optional · up to 64 UTF-8 bytes</span></span><div className="key-field"><input value={draft.hmac_key} type={showKey ? 'text' : 'password'} className="mono" onChange={e => onUpdate({ hmac_key: e.target.value })} placeholder="Leave empty for plain hashes" autoComplete="off" /><button type="button" className="icon-button" aria-label={showKey ? 'Hide secret key' : 'Show secret key'} onClick={() => setShowKey(!showKey)}>{showKey ? <EyeOff size={16} /> : <Eye size={16} />}</button></div><span className="field-help">Adds HMAC for MD5/SHA and keyed BLAKE2b.</span></label>}
          {id === 'password-generator' && <>
            <label className="field range-field"><span className="field-label">Password length <strong className="number-value">{draft.length}</strong></span><input aria-label="Password length" type="range" min="8" max="128" value={draft.length} onChange={e => onUpdate({ length: Number(e.target.value) })} /><div className="range-labels"><span>8 characters</span><span>128 characters</span></div></label>
            <label className="field"><span className="field-label">Number to generate</span><input className="number-input" type="number" min="1" max="20" value={draft.count} onChange={e => onUpdate({ count: e.target.valueAsNumber || 1 })} /></label>
            <div className="field"><span className="field-label">Character sets</span><div className="checkbox-list">{([['use_upper', 'Uppercase', 'A–Z'], ['use_lower', 'Lowercase', 'a–z'], ['use_digits', 'Numbers', '0–9'], ['use_symbols', 'Symbols', '!@#$%']] as const).map(([key, name, example]) => <label className="checkbox-row" key={key}><input type="checkbox" checked={draft[key]} onChange={e => onUpdate({ [key]: e.target.checked })} /><span>{name}</span><code>{example}</code></label>)}</div></div>
            <label className="checkbox-row standalone-check"><input type="checkbox" checked={draft.exclude_ambiguous} onChange={e => onUpdate({ exclude_ambiguous: e.target.checked })} /><span>Exclude ambiguous characters<small>Skip I, O, i, l, o, 0, and 1</small></span></label>
          </>}
          {session.error && <div className="inline-error" role="alert"><TriangleAlert size={16} /><span>{session.error}</span></div>}
          <div className="run-area"><button className="button primary run-button" type="submit" disabled={session.running || !native}>{session.running ? <LoaderCircle size={16} className="spin" /> : <Play size={15} fill="currentColor" />}{session.running ? 'Processing…' : tool.action}</button><span className="keyboard-hint">{navigator.platform.includes('Mac') ? '⌘' : 'Ctrl'} ↵</span></div>
        </div>
      </form>
      <section className="panel output-panel" aria-label="Tool output">
        <div className="panel-heading"><span><ChevronRight size={17} /> Result {ready && <Check className="success-text" size={14} />}</span><div className="output-actions"><button className="icon-button" aria-label="Copy result" title="Copy result" disabled={!ready} onClick={() => onCopy(session.resultText)}><Copy size={15} /></button><button className="icon-button" aria-label="Export result" title="Export result" disabled={!ready || !native} onClick={onExport}><ArrowDownToLine size={16} /></button></div></div>
        {session.changed && <div className="stale-banner">Input changed. Run the tool again to update this result.</div>}
        <div className="panel-body result-body" aria-live="polite">
          {session.running ? <div className="result-empty"><LoaderCircle size={30} className="spin" /><h3>Working on it</h3><p>Your input is being processed locally.</p></div> : session.execution ? <ResultView output={session.execution.output} input={session.inputAtRun} onCopy={onCopy} /> : <div className="result-empty"><div className={`empty-result-icon ${tool.color}`}><Icon size={27} strokeWidth={1.3} /></div><h3>Your result appears here</h3><p>{id === 'password-generator' ? 'Choose your options and generate a password.' : 'Add your input, or load a sample to try it out.'}</p><span className="empty-result-note">Stays on this device</span></div>}
        </div>
        {session.execution && <div className="result-footer"><span><span className="status-dot" /> Completed locally</span><span>{session.execution.durationMs < 1 ? '<1' : session.execution.durationMs} ms</span></div>}
        {id === 'base64' && ready && session.execution && 'result' in session.execution.output && <button className="reverse-button" onClick={() => onUpdate({ text: (session.execution!.output as { result: string }).result, mode: draft.mode === 'encode' ? 'decode' : 'encode' })}><ArrowLeftRight size={14} /> Use result as input and reverse operation</button>}
      </section>
    </div>
    <div className="workspace-footnote"><span className="status-dot" /> {tool.help}</div>
  </div>;
}

function HighlightedText({ text, matches }: { text: string; matches: RegexMatch[] }) {
  const parts = [];
  let cursor = 0;
  for (const [index, match] of matches.entries()) {
    parts.push(<span key={`text-${index}`}>{text.slice(cursor, match.start)}</span>);
    parts.push(<mark key={`match-${index}`} title={`Match ${index + 1}`}>{text.slice(match.start, match.end) || '¦'}</mark>);
    cursor = match.end;
  }
  parts.push(<span key="end">{text.slice(cursor)}</span>);
  return <pre className="highlighted-text mono">{parts}</pre>;
}

function ResultView({ output, input, onCopy }: { output: ToolOutput; input: string; onCopy: (text: string) => void }) {
  const [showPasswords, setShowPasswords] = useState(true);
  if ('result' in output) return <div className="plain-result"><div className="result-caption">{output.mode === 'encode' ? 'Encoded' : 'Decoded'} text <span>{output.result.length.toLocaleString()} characters</span></div><pre className="mono" data-testid="result-text">{output.result || <span className="muted">Empty output</span>}</pre></div>;
  if ('hashes' in output) return <div className="hash-results">{Object.entries(output.hashes).map(([algorithm, digest]) => <div className="hash-row" key={algorithm}><div className="result-caption">{algorithm}<button className="icon-button" aria-label={`Copy ${algorithm}`} onClick={() => onCopy(digest)}><Copy size={13} /></button></div><code>{digest}</code></div>)}</div>;
  if ('passwords' in output) return <div className="password-results"><div className="result-caption">{output.passwords.length} password{output.passwords.length === 1 ? '' : 's'} · {output.length} characters<button className="icon-button" aria-label={showPasswords ? 'Hide passwords' : 'Show passwords'} onClick={() => setShowPasswords(!showPasswords)}>{showPasswords ? <EyeOff size={15} /> : <Eye size={15} />}</button></div>{output.passwords.map((password, index) => <div className="password-row" key={index}><span className="row-number">{String(index + 1).padStart(2, '0')}</span><code>{showPasswords ? password : '•'.repeat(Math.min(password.length, 28))}</code><button className="icon-button" aria-label={`Copy password ${index + 1}`} onClick={() => onCopy(password)}><Copy size={15} /></button></div>)}<div className="info-note"><Check size={16} /> Generated locally. Each password includes every selected character set.</div></div>;
  if ('header' in output) return <div className="jwt-results"><div className="jwt-status"><span className={output.status === 'Expired' || output.status === 'Not yet valid' ? 'warning-badge' : 'neutral-badge'}>{output.status}</span><span className="muted small">Signature not verified</span></div>{Object.keys(output.time_claims).length > 0 && <div className="claims-list">{Object.entries(output.time_claims).map(([name, claim]) => <div key={name}><code>{name}</code><span>{claim.utc?.replace('T', ' ').replace('+00:00', ' UTC') || 'Outside supported date range'}</span></div>)}</div>}<div className="result-caption">Header</div><pre className="json-result mono">{JSON.stringify(output.header, null, 2)}</pre><div className="result-caption">Payload</div><pre className="json-result mono">{JSON.stringify(output.payload, null, 2)}</pre><div className="result-caption">Signature <span>encoded · unverified</span></div><pre className="json-result mono">{output.signature || '(empty)'}</pre></div>;
  return <div className="regex-results"><div className="regex-summary"><span className="neutral-badge">{output.match_count}{output.truncated ? '+' : ''} matches</span><span className="muted small">{output.is_full_match ? 'Full text matches' : 'Partial matching'}</span></div><HighlightedText text={input} matches={output.matches} />{output.match_count === 0 && <p className="muted small">No matches found. Adjust the expression or flags.</p>}{output.matches.slice(0, 100).map((match, index) => <div className="match-row" key={index}><div className="result-caption">Match {index + 1}<span>position {match.start}–{match.end}</span></div><code>{match.match || '(empty match)'}</code>{match.groups.length > 0 && <pre className="capture-groups mono">{JSON.stringify(Object.keys(match.named).length > 0 ? match.named : match.groups, null, 2)}</pre>}</div>)}{output.matches.length > 100 && <p className="muted small">Showing the first 100 matches. Copy or export for the complete result.</p>}</div>;
}

