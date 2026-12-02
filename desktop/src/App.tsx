import { useCallback, useEffect, useRef, useState } from 'react';
import { ArrowRight, Check, ChevronRight, Clock3, Command, Cpu, Grid2X2, HardDrive, Keyboard, Monitor, Moon, Search, Settings2, ShieldCheck, Star, Trash2, TriangleAlert, WifiOff, X } from 'lucide-react';
import ToolWorkspace from './components/ToolWorkspace';
import { clearActivity, copyText, defaultPreferences, errorMessage, exportResult, loadActivity, loadPreferences, native, runTool, savePreferences, type Activity, type Preferences } from './lib/desktop';
import { createSessions, emptyDraft, resultText, sampleDraft, themes, toolById, toolInput, tools, type Draft, type ToolDefinition, type ToolId } from './lib/tools';

type Page = 'tools' | 'favorites' | 'activity' | 'settings';
const pageLabels = { tools: 'All tools', favorites: 'Favorites', activity: 'Activity', settings: 'Settings' };
const mac = navigator.platform.includes('Mac');

export default function App() {
  const [page, setPage] = useState<Page>('tools');
  const [selected, setSelected] = useState<ToolId | null>(null);
  const [preferences, setPreferences] = useState(defaultPreferences);
  const preferencesRef = useRef(preferences);
  const preferenceQueue = useRef(Promise.resolve());
  const [loaded, setLoaded] = useState(false);
  const [sessions, setSessions] = useState(createSessions);
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState('All');
  const [palette, setPalette] = useState(false);
  const [activity, setActivity] = useState<Activity[]>([]);
  const [activityVersion, setActivityVersion] = useState(0);
  const [activityLoading, setActivityLoading] = useState(false);
  const [toast, setToast] = useState<{ text: string; error: boolean } | null>(null);
  const [startupError, setStartupError] = useState('');

  const notify = useCallback((text: string, error = false) => setToast({ text, error }), []);
  useEffect(() => { if (!toast) return; const timer = setTimeout(() => setToast(null), 4200); return () => clearTimeout(timer); }, [toast]);
  useEffect(() => {
    let cancelled = false;
    loadPreferences().then(value => { if (!cancelled) { setPreferences(value); preferencesRef.current = value; } }).catch(error => { if (!cancelled) setStartupError(`Preferences could not be loaded: ${errorMessage(error)}`); }).finally(() => { if (!cancelled) setLoaded(true); });
    return () => { cancelled = true; };
  }, []);
  useEffect(() => { document.documentElement.dataset.theme = preferences.theme; }, [preferences.theme]);
  useEffect(() => {
    const handler = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') { event.preventDefault(); setPalette(value => !value); }
      if (event.key === '/' && !event.metaKey && !event.ctrlKey && !['INPUT', 'TEXTAREA'].includes((event.target as HTMLElement).tagName) && !(event.target as HTMLElement).isContentEditable) {
        const search = document.querySelector<HTMLInputElement>('.catalog-search input');
        if (search) { event.preventDefault(); search.focus(); }
      }
    };
    document.addEventListener('keydown', handler);
    return () => document.removeEventListener('keydown', handler);
  }, []);
  useEffect(() => {
    if (page !== 'activity' || selected) return;
    let cancelled = false;
    setActivityLoading(true);
    loadActivity().then(entries => { if (!cancelled) setActivity(entries); }).catch(error => notify(errorMessage(error), true)).finally(() => { if (!cancelled) setActivityLoading(false); });
    return () => { cancelled = true; };
  }, [page, selected, activityVersion, notify]);

  const updatePreferences = (patch: Partial<Preferences>) => {
    if (!loaded) return;
    const next = { ...preferencesRef.current, ...patch };
    preferencesRef.current = next;
    setPreferences(next);
    preferenceQueue.current = preferenceQueue.current.then(async () => { await savePreferences(next); }).catch(error => notify(`Preferences could not be saved: ${errorMessage(error)}`, true));
  };
  const favorite = (id: ToolId) => updatePreferences({ favorites: preferencesRef.current.favorites.includes(id) ? preferencesRef.current.favorites.filter(value => value !== id) : [...preferencesRef.current.favorites, id] });
  const navigate = (next: Page) => { setPage(next); setSelected(null); setQuery(''); setCategory('All'); };
  const openTool = (id: ToolId) => { setSelected(id); setPalette(false); window.scrollTo(0, 0); };
  const updateDraft = (id: ToolId, patch: Partial<Draft>) => setSessions(current => ({ ...current, [id]: { ...current[id], draft: { ...current[id].draft, ...patch }, error: '', changed: current[id].execution !== null } }));
  const execute = async (id: ToolId) => {
    const draft = { ...sessions[id].draft, flags: [...sessions[id].draft.flags] };
    const request = JSON.stringify(toolInput(id, draft));
    setSessions(current => ({ ...current, [id]: { ...current[id], running: true, error: '', execution: null, changed: false } }));
    try {
      const execution = await runTool(id, draft);
      setSessions(current => ({ ...current, [id]: { ...current[id], execution, resultText: resultText(execution.output), inputAtRun: draft.text, running: false, changed: JSON.stringify(toolInput(id, current[id].draft)) !== request } }));
      setActivityVersion(value => value + 1);
      if (execution.warning) notify(execution.warning, true);
    } catch (error) {
      setSessions(current => ({ ...current, [id]: { ...current[id], running: false, error: errorMessage(error) } }));
    }
  };
  const copy = (text: string) => { copyText(text).then(() => notify('Copied to clipboard')).catch(error => notify(`Copy failed: ${errorMessage(error)}`, true)); };
  const saveResult = async (id: ToolId) => {
    const session = sessions[id];
    try {
      const structured = id === 'jwt-decoder' || id === 'regex-tester';
      if (await exportResult(session.resultText, structured ? 'json' : 'txt')) notify('Result exported');
    } catch (error) { notify(errorMessage(error), true); }
  };
  const deleteHistory = async () => {
    try { await clearActivity(); setActivity([]); setActivityVersion(value => value + 1); notify('Activity cleared'); }
    catch (error) { notify(errorMessage(error), true); }
  };
  const filtered = tools.filter(tool => (page !== 'favorites' || preferences.favorites.includes(tool.id)) && (category === 'All' || tool.category === category) && `${tool.name} ${tool.description} ${tool.tags.join(' ')}`.toLowerCase().includes(query.toLowerCase()));

  return <div className="app-shell">
    <aside className="sidebar" aria-label="Main navigation">
      <button className="brand" onClick={() => navigate('tools')} aria-label="MockTools home"><span className="brand-mark"><Cpu size={24} strokeWidth={1.6} /></span><span>Mock<span className="brand-light">Tools</span><small>DESKTOP WORKSPACE</small></span></button>
      <div className="sidebar-section-label">WORKSPACE</div>
      <nav className="main-nav">{([['tools', Grid2X2, 'All tools'], ['favorites', Star, 'Favorites'], ['activity', Clock3, 'Activity']] as const).map(([id, Icon, label]) => <button key={id} className={`nav-button ${page === id && !selected ? 'active' : ''}`} onClick={() => navigate(id)}><Icon size={18} /><span>{label}</span>{id === 'tools' ? <span className="nav-count">05</span> : id === 'favorites' && preferences.favorites.length > 0 ? <span className="nav-count">{preferences.favorites.length}</span> : null}</button>)}</nav>
      <div className="sidebar-divider" />
      <div className="sidebar-section-label quick-label">QUICK ACCESS <span>↗</span></div>
      <nav className="quick-nav" aria-label="Quick access tools">{tools.map(tool => { const Icon = tool.icon; return <button key={tool.id} onClick={() => openTool(tool.id)} className={`quick-tool ${selected === tool.id ? 'selected' : ''}`}><Icon size={16} className={`text-${tool.color}`} /><span>{tool.shortName}</span>{preferences.favorites.includes(tool.id) && <Star size={10} className="small-star" fill="currentColor" />}</button>; })}</nav>
      <div className="sidebar-bottom"><button className={`nav-button ${page === 'settings' && !selected ? 'active' : ''}`} onClick={() => navigate('settings')}><Settings2 size={18} /><span>Settings</span></button><button className="sidebar-search" onClick={() => setPalette(true)}><Search size={15} /><span>Find a tool</span><kbd>{mac ? '⌘' : 'Ctrl'} K</kbd></button><div className="workspace-identity"><div className="identity-symbol"><HardDrive size={16} /></div><div>Standalone workspace<small><span className="status-dot" /> On this device</small></div><span className="version-label">v0.1</span></div></div>
    </aside>
    <div className="main-shell">
      <header className="topbar"><div className="topbar-breadcrumb"><span>Workspace</span><ChevronRight size={13} /><strong>{selected ? toolById[selected].name : pageLabels[page]}</strong></div><div className="topbar-right"><span className="offline-status"><span className="status-dot" /> {native ? 'Offline ready' : 'Interface preview'}</span><div className="topbar-separator" /><button className="topbar-command" aria-label="Open command palette" onClick={() => setPalette(true)}><Command size={16} /><kbd>{mac ? '⌘' : 'Ctrl'} K</kbd></button></div></header>
      <main>
        {!native && <div className="preview-banner"><Monitor size={16} /> Interface preview. Open the desktop app to run tools and save preferences.</div>}
        {startupError && <div className="startup-error" role="alert"><TriangleAlert size={16} />{startupError}<button className="icon-button" aria-label="Dismiss preferences error" onClick={() => setStartupError('')}><X size={15} /></button></div>}
        {selected ? <ToolWorkspace key={selected} id={selected} session={sessions[selected]} favorite={preferences.favorites.includes(selected)} onBack={() => setSelected(null)} onFavorite={() => favorite(selected)} onUpdate={patch => updateDraft(selected, patch)} onClear={() => setSessions(current => ({ ...current, [selected]: { draft: emptyDraft(), execution: null, resultText: '', error: '', running: false, changed: false, inputAtRun: '' } }))} onSample={() => updateDraft(selected, sampleDraft(selected, sessions[selected].draft))} onRun={() => { void execute(selected); }} onCopy={copy} onExport={() => { void saveResult(selected); }} />
          : page === 'settings' ? <div className="settings-page page-enter"><PageHeading eyebrow="MAKE IT YOURS" title="Your workspace, your way." description="A few preferences to keep your tools comfortable and close." /><section className="settings-section"><div className="settings-section-title"><Moon size={18} /><div><h2>Appearance</h2><p>Choose a theme for your workspace.</p></div></div><div className="theme-grid">{themes.map(([id, name, color]) => <button key={id} className={`theme-option ${preferences.theme === id ? 'selected' : ''}`} disabled={!loaded} aria-pressed={preferences.theme === id} onClick={() => updatePreferences({ theme: id })}><span className="theme-preview" style={{ background: ['ember', 'arctic', 'rose', 'sand'].includes(id) ? '#edf0f3' : '#161922' }}><i style={{ background: color }} /><i style={{ background: color }} /><i style={{ background: color }} /></span><span>{name}</span>{preferences.theme === id && <Check size={15} />}</button>)}</div></section><section className="settings-section"><div className="settings-section-title"><Clock3 size={18} /><div><h2>Local activity</h2><p>Keep the last 200 successful executions: tool, time, and duration.</p></div></div><label className="settings-toggle"><div><strong>Remember tool activity</strong><span>Inputs, outputs, passwords, and tokens are never saved in activity.</span></div><input type="checkbox" role="switch" aria-label="Remember tool activity" checked={preferences.recordActivity} disabled={!loaded} onChange={e => updatePreferences({ recordActivity: e.target.checked })} /></label><button className="button subtle danger" onClick={() => { void deleteHistory(); }}><Trash2 size={14} /> Clear activity</button></section><section className="settings-section about-section"><div className="settings-section-title"><Cpu size={18} /><div><h2>MockTools Desktop <span className="neutral-badge">0.1.0 · PoC</span></h2><p>Standalone utilities for testing analyst workflows before transfer to SocTools.</p></div></div><div className="about-details"><span><WifiOff size={15} /> All five tools work offline</span><span><HardDrive size={15} /> Preferences are stored on this device</span><span><Keyboard size={15} /> {mac ? '⌘' : 'Ctrl'} K to find a tool · {mac ? '⌘' : 'Ctrl'} Enter to run</span></div></section></div>
          : page === 'activity' ? <div className="activity-page page-enter"><div className="heading-with-action"><PageHeading eyebrow="ON THIS DEVICE" title="A little context for your work." description="Your recent tool runs. Just the metadata, never the contents." /><button className="button secondary" onClick={() => { void deleteHistory(); }} disabled={!activity.length}><Trash2 size={14} /> Clear history</button></div>{!preferences.recordActivity && <div className="info-banner">Activity recording is turned off. Change this in Settings.</div>}{activityLoading ? <div className="empty-page"><Clock3 size={30} /><h2>Loading activity…</h2></div> : activity.length ? <div className="activity-table"><div className="activity-table-head"><span>Tool</span><span>Executed</span><span>Duration</span><span /></div>{activity.map(entry => { const tool = toolById[entry.toolId]; if (!tool) return null; const Icon = tool.icon; return <button className="activity-row" key={entry.id} onClick={() => openTool(entry.toolId)}><span><i className={`small-tool-symbol ${tool.color}`}><Icon size={16} /></i>{tool.name}</span><time dateTime={entry.createdAt}>{new Date(entry.createdAt).toLocaleString()}</time><code>{entry.durationMs < 1 ? '<1' : entry.durationMs} ms</code><ChevronRight size={14} /></button>; })}</div> : <div className="empty-page"><Clock3 size={32} /><h2>A fresh workspace</h2><p>Your tool runs will appear here as you work.</p><button className="button secondary" onClick={() => navigate('tools')}>Explore tools <ArrowRight size={14} /></button></div>}</div>
          : <div className="catalog-page page-enter"><div className="catalog-intro"><PageHeading eyebrow={page === 'favorites' ? 'YOUR SHORTLIST' : 'SMALL TOOLS. USEFUL WORK.'} title={page === 'favorites' ? 'The tools you come back to.' : 'Your everyday toolkit.'} description={page === 'favorites' ? 'Your go-to utilities, one click away.' : 'Decode, inspect, and explore. Everything runs right here.'} /><div className="local-summary"><div className="summary-icon"><WifiOff size={19} /></div><div><strong>Local by default</strong><span>No account. No server.</span></div></div></div>
            <div className="catalog-toolbar"><label className="catalog-search"><Search size={18} /><input aria-label="Search tools" value={query} onChange={e => setQuery(e.target.value)} placeholder="Search your tools…" />{query && <button className="icon-button" aria-label="Clear search" onClick={() => setQuery('')}><X size={14} /></button>}<kbd>/</kbd></label><div className="category-tabs" role="group" aria-label="Tool category">{['All', 'Security', 'Developer'].map(value => <button key={value} aria-pressed={category === value} className={category === value ? 'active' : ''} onClick={() => setCategory(value)}>{value === 'All' ? 'All tools' : value}{value === 'All' && <span>{page === 'favorites' ? preferences.favorites.length : tools.length}</span>}</button>)}</div></div>
            <div className="catalog-section-heading"><h2>{page === 'favorites' ? 'FAVORITE TOOLS' : category === 'All' ? 'TOOL LIBRARY' : `${category.toUpperCase()} TOOLS`}</h2><span>{filtered.length} tool{filtered.length === 1 ? '' : 's'} available</span></div>
            {filtered.length > 0 ? <div className="tool-grid">{filtered.map(tool => <ToolCard key={tool.id} tool={tool} favorite={preferences.favorites.includes(tool.id)} canFavorite={loaded} onOpen={() => openTool(tool.id)} onFavorite={() => favorite(tool.id)} />)}</div> : <div className="empty-page">{page === 'favorites' && !query ? <Star size={32} /> : <Search size={32} />}<h2>{page === 'favorites' && !query ? 'Keep your favorites close' : 'No tools found'}</h2><p>{page === 'favorites' && !query ? 'Star a tool in the library to add it to your shortlist.' : 'Try another search or category.'}</p><button className="button secondary" onClick={() => { if (page === 'favorites') navigate('tools'); else { setQuery(''); setCategory('All'); } }}>{page === 'favorites' ? 'Browse all tools' : 'Reset filters'} <ArrowRight size={14} /></button></div>}
            <div className="catalog-footer"><span><ShieldCheck size={15} /> Your input stays on this device.</span><button onClick={() => setPalette(true)}><Keyboard size={15} /> Move faster with {mac ? '⌘' : 'Ctrl'} K <ArrowRight size={13} /></button></div>
          </div>}
      </main>
      <footer className="statusbar"><span><span className="status-dot" /> {native ? 'Standalone' : 'Browser preview'} <i /> MockTools Desktop</span><span>Built for the work in front of you. <span className="statusbar-version">v0.1.0</span></span></footer>
    </div>
    {palette && <CommandPalette onClose={() => setPalette(false)} onSelect={openTool} />}
    {toast && <div className={`toast ${toast.error ? 'error' : ''}`} role={toast.error ? 'alert' : 'status'}>{toast.error ? <TriangleAlert size={16} /> : <Check size={16} />}<span>{toast.text}</span><button className="icon-button" aria-label="Dismiss notification" onClick={() => setToast(null)}><X size={14} /></button></div>}
  </div>;
}

function PageHeading({ eyebrow, title, description }: { eyebrow: string; title: string; description: string }) {
  return <div className="page-heading"><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p></div>;
}

function ToolCard({ tool, favorite, canFavorite, onOpen, onFavorite }: { tool: ToolDefinition; favorite: boolean; canFavorite: boolean; onOpen: () => void; onFavorite: () => void }) {
  const Icon = tool.icon;
  return <article className={`tool-card card-${tool.color}`}><div className="tool-card-top"><div className={`tool-symbol ${tool.color}`}><Icon size={24} strokeWidth={1.6} /></div><button className={`icon-button star-button ${favorite ? 'is-favorite' : ''}`} aria-label={`${favorite ? 'Unfavorite' : 'Favorite'} ${tool.name}`} aria-pressed={favorite} disabled={!canFavorite} onClick={onFavorite}><Star size={17} fill={favorite ? 'currentColor' : 'none'} /></button></div><div className="tool-category">{tool.category}</div><h3><button onClick={onOpen}>{tool.name}</button></h3><p>{tool.description}</p><div className="tool-tags">{tool.tags.map(tag => <span key={tag}>{tag}</span>)}</div><button className="open-tool" onClick={onOpen} aria-label={`Open ${tool.name}`}><span>Open tool</span><ArrowRight size={17} /></button></article>;
}

function CommandPalette({ onClose, onSelect }: { onClose: () => void; onSelect: (id: ToolId) => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [query, setQuery] = useState('');
  const [index, setIndex] = useState(0);
  const matching = tools.filter(tool => `${tool.name} ${tool.description} ${tool.tags.join(' ')}`.toLowerCase().includes(query.toLowerCase()));
  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null;
    const element = dialog.current;
    element?.showModal();
    return () => { element?.close(); previous?.focus(); };
  }, []);
  return <dialog className="command-dialog" ref={dialog} onCancel={event => { event.preventDefault(); onClose(); }} onClick={event => { if (event.target === dialog.current) onClose(); }} aria-label="Find a tool"><div className="command-inner"><div className="command-search"><Search size={20} /><input autoFocus aria-label="Find a tool" placeholder="What are you working on?" value={query} onChange={e => { setQuery(e.target.value); setIndex(0); }} onKeyDown={e => { if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); setIndex(value => matching.length ? (value + (e.key === 'ArrowDown' ? 1 : matching.length - 1)) % matching.length : 0); } if (e.key === 'Enter' && matching[index]) { e.preventDefault(); onSelect(matching[index].id); } }} /><button className="key-button" onClick={onClose}>esc</button></div><div className="command-results" role="listbox" aria-label="Matching tools">{matching.length ? matching.map((tool, i) => { const Icon = tool.icon; return <button key={tool.id} role="option" aria-selected={index === i} onMouseEnter={() => setIndex(i)} onClick={() => onSelect(tool.id)} className={index === i ? 'selected' : ''}><span className={`small-tool-symbol ${tool.color}`}><Icon size={18} /></span><span>{tool.name}<small>{tool.category}</small></span><ChevronRight size={15} /></button>; }) : <p className="command-no-results">No matching tools. Try another search.</p>}</div><div className="command-footer"><span>↑ ↓ to navigate</span><span>↵ to open</span><span><Cpu size={12} /> MockTools</span></div></div></dialog>;
}
