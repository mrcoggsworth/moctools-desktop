import { invoke, isTauri } from '@tauri-apps/api/core';
import { writeText } from '@tauri-apps/plugin-clipboard-manager';
import { type Execution, type ToolId, type Draft, toolInput } from './tools';

export const native = isTauri();
export interface Preferences { theme: string; favorites: ToolId[]; recordActivity: boolean }
export interface Activity { id: number; toolId: ToolId; createdAt: string; durationMs: number }
export const defaultPreferences: Preferences = { theme: 'midnight', favorites: [], recordActivity: true };

export const loadPreferences = () => native ? invoke<Preferences>('load_preferences') : Promise.resolve(defaultPreferences);
export const savePreferences = (preferences: Preferences) => native ? invoke<Preferences>('save_preferences', { preferences }) : Promise.resolve(preferences);
export const loadActivity = () => native ? invoke<Activity[]>('load_activity') : Promise.resolve([]);
export const clearActivity = () => native ? invoke<void>('clear_activity') : Promise.resolve();

export function runTool(id: ToolId, draft: Draft): Promise<Execution> {
  if (!native) return Promise.reject(new Error('Open the desktop app to run local tools.'));
  return invoke<Execution>('run_tool', { toolId: id, input: toolInput(id, draft) });
}

export const copyText = (text: string) => native ? writeText(text) : navigator.clipboard.writeText(text);

export function exportResult(text: string, format: 'txt' | 'json') {
  if (!native) return Promise.reject(new Error('Open the desktop app to export results.'));
  return invoke<boolean>('export_result', { text, format });
}

export function errorMessage(error: unknown) {
  return error instanceof Error ? error.message : String(error);
}
