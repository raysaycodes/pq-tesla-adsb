// Copy ../results/*.json into public/results so the dashboard can read them in static mode.
import { cpSync, existsSync, mkdirSync, readdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const src = join(here, '..', '..', 'results');
const dst = join(here, '..', 'public', 'results');
if (!existsSync(src)) {
  console.error(`results directory not found: ${src} (run "make reproduce" first)`);
  process.exit(1);
}
mkdirSync(dst, { recursive: true });
for (const f of readdirSync(src).filter((f) => f.endsWith('.json') && f !== 'schema.json')) {
  cpSync(join(src, f), join(dst, f));
}
console.log(`copied results to ${dst}`);
