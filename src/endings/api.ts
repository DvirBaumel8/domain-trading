import type { FastifyInstance } from 'fastify';
import { z } from 'zod';
import { toJerusalemIso } from '../core/dates.js';
import { normalizeDomain } from '../domain-name.js';
import { AppError } from '../http/errors.js';
import type { EndingsFn, EndingsResult } from './check.js';

function present(r: EndingsResult) {
  return {
    domain: r.domain,
    checked_at: toJerusalemIso(r.checkedAt),
    cached: r.cached,
    endings: r.endings.map((e) => ({
      tld: e.tld, name: e.name, registered: e.registered, created: e.created, resolves: e.resolves, site: e.site,
      http_status: e.httpStatus, final_host: e.finalHost, unknown: e.unknown,
    })),
  };
}

const Query = z.object({ domain: z.string().min(1) });

/** `GET /other-endings?domain=name.com`: what the same name looks like on .ai and .io. Display and logging only. */
export function registerEndings(app: FastifyInstance, service: { check: EndingsFn }): void {
  app.get('/other-endings', async (req) => {
    const q = Query.safeParse(req.query);
    if (!q.success) throw new AppError(400, 'VALIDATION_ERROR', 'The domain query parameter is required');
    return present(await service.check(normalizeDomain(q.data.domain)));
  });
}
