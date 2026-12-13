// CR-OUTCOMES-P1 D6: `<url>?ref=x-<postid>` for the site hosts the AVC and GHL pages use. Nothing else.
export const REF_HOSTS: readonly string[] = ['answertrackerai.com', 'check.answertrackerai.com'];
export const POST_ID_RE = /^[0-9]{5,25}$/;

export function tagLink(postId: string, url: string): string {
  if (!POST_ID_RE.test(postId)) throw new Error('post id must be 5-25 digits');
  let u: URL;
  try { u = new URL(url); } catch { throw new Error('not a URL'); }
  if (u.protocol !== 'https:' || u.username || u.password || u.port || !REF_HOSTS.includes(u.hostname)) throw new Error('host is not allowed');
  u.searchParams.set('ref', `x-${postId}`);
  return u.toString();
}
