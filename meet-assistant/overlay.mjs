import { spawn, execFile } from 'node:child_process';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createInterface } from 'node:readline';
import { promisify } from 'node:util';

const panels = new Map();
const opening = new Map();
const visibility = new WeakMap();
export function panelVisibility(id) {
  return visibility.get(panels.get(id)) ?? 'closed';
}
let binary;
async function compile() {
  const dir = await mkdtemp(join(tmpdir(), 'meet-panel-'));
  const path = join(dir, 'panel');
  try {
    await promisify(execFile)('swiftc', [fileURLToPath(new URL('Overlay.swift', import.meta.url)), '-o', path]);
  } catch (err) {
    await rm(dir, { recursive: true, force: true });
    throw err;
  }
  return path;
}

export async function showPanel(id, state, onEvent) {
  if (panels.has(id)) return updatePanel(id, state);
  const pending = opening.get(id);
  if (pending) {
    Object.assign(pending.state, state);
    return pending.promise;
  }
  const entry = {state: {...state}};
  opening.set(id, entry);
  binary ??= compile().catch(err => { binary = null; throw err; });
  entry.promise = binary.then(path => {
    if (opening.get(id) !== entry) return;
    const fontPath = fileURLToPath(new URL('fonts/IBMPlexMono-Thin.ttf', import.meta.url));
    const panel = spawn(path, entry.state.startHidden === 'true' ? [fontPath, '--hidden'] : [fontPath], { stdio: ['pipe', 'pipe', 'ignore'] });
    createInterface({input: panel.stdout}).on('line', line => {
      if (panels.get(id) !== panel) return;
      if (line === 'visible' || line === 'hidden') visibility.set(panel, line);
      else if (line !== 'read' && line !== 'review') return;
      onEvent(line);
    });
    panels.set(id, panel);
    panel.once('exit', () => {
      if (panels.get(id) !== panel) return;
      panels.delete(id);
      onEvent('closed');
    });
    panel.stdin.on('error', () => {});
    updatePanel(id, entry.state);
  }).finally(() => { if (opening.get(id) === entry) opening.delete(id); });
  return entry.promise;
}
export function updatePanel(id, state) {
  const pending = opening.get(id);
  if (pending && !panels.has(id)) Object.assign(pending.state, state);
  panels.get(id)?.stdin.write(JSON.stringify(state) + '\n');
}
export function closePanel(id) {
  opening.delete(id);
  panels.get(id)?.stdin.end();
  panels.delete(id);
}
