import { test, expect, type Page } from '@playwright/test';

// UI tests use an explicit test-only native bridge. Rust execution is covered by
// cargo tests; packaged WebView/permission checks are separate native smoke tests.
async function mockDesktop(page: Page) {
  await page.addInitScript(() => {
    const recorded: { command: string; args: Record<string, unknown> }[] = [];
    let activity: { id: number; toolId: string; createdAt: string; durationMs: number }[] = [];
    Object.assign(window, {
      isTauri: true,
      __TEST_COMMANDS__: recorded,
      __TAURI_INTERNALS__: {
        invoke: async (command: string, args: Record<string, unknown> = {}) => {
          recorded.push({ command, args });
          if (command === 'load_preferences') return JSON.parse(sessionStorage.getItem('test-preferences') || '{"theme":"midnight","favorites":[],"recordActivity":true}');
          if (command === 'save_preferences') { sessionStorage.setItem('test-preferences', JSON.stringify(args.preferences)); return args.preferences; }
          if (command === 'load_activity') return activity;
          if (command === 'clear_activity') { activity = []; return; }
          if (command === 'export_result') return true;
          if (command.startsWith('plugin:clipboard-manager|')) return;
          if (command === 'run_tool') {
            const input = args.input as Record<string, unknown>;
            let output;
            if (args.toolId === 'base64') {
              if (input.text === '%%%') throw 'Invalid Base64 for the selected alphabet.';
              output = { result: input.mode === 'decode' ? 'Hello, analyst.' : 'SGVsbG8sIGFuYWx5c3Qu', mode: input.mode, variant: input.variant };
            } else if (args.toolId === 'hash-generator') output = { hashes: { 'SHA-256': 'd7a8fbb307d7809469ca9abcb0082e4f8d5651e46d3cdb762d02d0bf37c9e592' }, keyed: false };
            else if (args.toolId === 'jwt-decoder') output = { header: { alg: 'HS256' }, payload: { sub: 'demo-analyst' }, signature: 'example-signature', time_claims: {}, status: 'Not expired', signature_verified: false };
            else if (args.toolId === 'password-generator') output = { passwords: ['SyntheticTestOnly8!'], charset_size: 80, length: input.length };
            else output = { matches: [{ match: '192.0.2.14', start: 27, end: 37, groups: ['192.0.2.14'], named: { ip: '192.0.2.14' } }], match_count: 1, truncated: false, is_full_match: false, engine: 'Rust regex' };
            activity = [{ id: activity.length + 1, toolId: args.toolId as string, createdAt: '2026-11-12T20:00:00Z', durationMs: 2 }, ...activity];
            return { output, durationMs: 2, warning: null };
          }
          throw new Error(`Unexpected command: ${command}`);
        },
      },
    });
  });
}

test('library search, categories, favorites, and theme navigation', async ({ page }) => {
  await mockDesktop(page);
  await page.goto('/');
  await expect(page.locator('.tool-card')).toHaveCount(5);
  await page.getByRole('button', { name: 'Developer', exact: true }).click();
  await expect(page.locator('.tool-card')).toHaveCount(1);
  await expect(page.locator('.tool-card h3')).toHaveText('Regex Tester');
  await page.getByRole('button', { name: 'All tools 5', exact: true }).click();
  await page.getByRole('textbox', { name: 'Search tools' }).fill('token');
  await expect(page.locator('.tool-card')).toHaveCount(1);
  await page.getByRole('button', { name: 'Clear search' }).click();
  await page.getByRole('button', { name: 'Favorite Base64', exact: true }).click();
  await page.locator('.main-nav').getByRole('button', { name: 'Favorites' }).click();
  await expect(page.locator('.tool-card')).toHaveCount(1);
  await page.getByRole('button', { name: 'Settings', exact: true }).click();
  await page.getByRole('button', { name: 'Arctic', exact: true }).click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'arctic');
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'arctic');
  await page.locator('.main-nav').getByRole('button', { name: 'Favorites' }).click();
  await expect(page.locator('.tool-card h3')).toHaveText('Base64');
});

test('Base64 command, stale result handling, reverse operation, and draft preservation', async ({ page }) => {
  await mockDesktop(page);
  await page.goto('/');
  await page.getByRole('button', { name: 'Open Base64', exact: true }).click();
  await page.getByRole('button', { name: 'Load sample' }).click();
  await page.getByRole('button', { name: 'Convert text' }).click();
  await expect(page.getByTestId('result-text')).toHaveText('SGVsbG8sIGFuYWx5c3Qu');
  await page.getByRole('button', { name: 'Copy result', exact: true }).click();
  await expect(page.getByRole('status')).toHaveText('Copied to clipboard');
  await page.getByRole('button', { name: 'Use result as input and reverse operation' }).click();
  await expect(page.locator('.stale-banner')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Copy result', exact: true })).toBeDisabled();
  await page.getByRole('button', { name: 'Convert text' }).click();
  await expect(page.getByTestId('result-text')).toHaveText('Hello, analyst.');
  await page.getByRole('button', { name: 'All tools', exact: true }).click();
  await page.getByRole('button', { name: 'Open Base64', exact: true }).click();
  await expect(page.getByRole('textbox', { name: 'Input text' })).toHaveValue('SGVsbG8sIGFuYWx5c3Qu');
  await expect(page.getByTestId('result-text')).toHaveText('Hello, analyst.');
  await page.getByRole('button', { name: 'Export result', exact: true }).click();
  await expect(page.getByRole('status')).toHaveText('Result exported');
  await page.getByRole('textbox', { name: 'Input text' }).fill('%%%');
  await page.getByRole('button', { name: 'Convert text' }).click();
  await expect(page.getByRole('alert')).toContainText('Invalid Base64');
});

test('other tool result views render and activity clears', async ({ page }) => {
  await mockDesktop(page);
  await page.goto('/');
  for (const [name, action, result] of [
    ['Hash Generator', 'Generate hashes', '.hash-results'],
    ['JWT Decoder', 'Inspect token', '.jwt-results'],
    ['Password Generator', 'Generate passwords', '.password-results'],
    ['Regex Tester', 'Test expression', '.regex-results'],
  ]) {
    await page.getByRole('button', { name: `Open ${name}`, exact: true }).click();
    await page.getByRole('button', { name: 'Load sample' }).click();
    await page.getByRole('button', { name: action, exact: true }).click();
    await expect(page.locator(result)).toBeVisible();
    if (name === 'JWT Decoder') await expect(page.getByText('Signature not verified', { exact: true })).toBeVisible();
    if (name === 'Password Generator') {
      await page.getByRole('button', { name: 'Hide passwords', exact: true }).click();
      await expect(page.locator('.password-row code')).not.toHaveText('SyntheticTestOnly8!');
    }
    await page.getByRole('button', { name: 'All tools', exact: true }).click();
  }
  await page.locator('.main-nav').getByRole('button', { name: 'Activity', exact: true }).click();
  await expect(page.locator('.activity-row')).toHaveCount(4);
  await page.getByRole('button', { name: 'Clear history' }).click();
  await expect(page.locator('.activity-row')).toHaveCount(0);
  await expect(page.getByRole('heading', { name: 'A fresh workspace' })).toBeVisible();
});

test('command palette opens with keyboard and activates a tool', async ({ page }) => {
  await mockDesktop(page);
  await page.goto('/');
  await page.keyboard.press('ControlOrMeta+k');
  const dialog = page.getByRole('dialog', { name: 'Find a tool' });
  await expect(dialog).toBeVisible();
  await dialog.getByRole('textbox', { name: 'Find a tool' }).fill('jwt');
  await page.keyboard.press('Enter');
  await expect(page.getByRole('heading', { name: 'JWT Decoder', exact: true })).toBeVisible();
  await expect(dialog).not.toBeVisible();
});

test('minimum desktop size and screenshots have no horizontal overflow', async ({ page }) => {
  await mockDesktop(page);
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto('/');
  await page.screenshot({ path: 'test-results/catalog.png', fullPage: true });
  await page.setViewportSize({ width: 850, height: 620 });
  await expect(page.locator('.tool-card')).toHaveCount(5);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await page.getByRole('button', { name: 'Open Password Generator', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Generate passwords', exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  expect(errors).toEqual([]);
});

test('browser preview makes native execution unavailable explicitly', async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('.preview-banner')).toContainText('Open the desktop app');
  await page.getByRole('button', { name: 'Open Base64', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Convert text', exact: true })).toBeDisabled();
});
