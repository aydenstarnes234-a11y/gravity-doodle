// The seed profile (exported from secondbrain/seed.py by scripts/make_golden.py). Used by "Reset to seed profile".
import data from './seed.json';
import type { Store } from './store';

export function seed(store: Store) {
  for (const f of data.facts) store.addFact(f.category, f.data as Record<string, unknown>, 'seed');
  for (const n of data.no_school) store.addFact('no_school', n, 'seed');
}

/** The seed as a ready-to-save state document (for loading it into Claude storage). */
export const SEED = data;
