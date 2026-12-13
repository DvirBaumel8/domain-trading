// npm exec tsx scripts/xref.ts <post-id> <https url>: prints the tagged link, writes nothing.
import { tagLink } from '../src/outcomes/xref.js';

const [id, url] = process.argv.slice(2);
try {
  if (!id || !url) throw new Error('usage: xref <post-id> <https url>');
  console.log(tagLink(id, url));
} catch (e) {
  console.error((e as Error).message);
  process.exit(1);
}
