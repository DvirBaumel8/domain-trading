// CR-OUTCOMES-P1 part D: one line per service, fixed plain wording. `no data source` where a service has no numbers.
import type { Line, OutcomeRow } from './schema.js';

const SERVICES: readonly [Line, string][] = [['avc', 'AI visibility check'], ['ghl', 'GHL app'], ['apify', 'Apify actors']];
const TRY = { interest: 'make the first screen say what the check shows', buy: 'look at the checkout step and the price page' } as const;

export function dropoff(rows: readonly OutcomeRow[]): string[] {
  return SERVICES.map(([line, name]) => {
    const sum = (m: string): number | null => { const r = rows.filter((x) => x.line === line && x.metric === m && x.ref === null && x.window === 'week'); return r.length ? r.reduce((s, x) => s + x.value, 0) : null; };
    const visits = sum('visits');
    if (visits === null) return `${name}: no data source`;
    const interested = (sum('free_checks') ?? 0) + (sum('checkout_clicks') ?? 0);
    const bought = sum('paid_orders') ?? 0;
    const lose1 = visits - Math.min(interested, visits), lose2 = interested - Math.min(bought, interested);
    const biggest = visits === 0 ? 'no visitors' : lose1 >= lose2 ? `visit to interest. Try: ${TRY.interest}` : `interest to purchase. Try: ${TRY.buy}`;
    return `${name}: entered ${visits}, interested ${interested}, bought ${bought}; biggest drop: ${biggest}`;
  });
}
