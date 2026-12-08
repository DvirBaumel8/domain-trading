// The 12 crawler tokens checked in robots.txt, their class and what blocking each one does.
// class: search | training | user

export const OAI = 'https://developers.openai.com/api/docs/bots';
export const ANTHROPIC =
  'https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler';
export const GOOGLE_CRAWLERS = 'https://developers.google.com/crawling/docs/crawlers-fetchers/google-common-crawlers';

/** @type {{token:string, cls:'search'|'training'|'user', what:string, effect:string, sources:string[]}[]} */
export const BOTS = [
  {
    token: 'OAI-SearchBot',
    cls: 'search',
    what: "OpenAI's search crawler.",
    effect: 'Sites that opt out will not be shown in ChatGPT search answers, though they can still appear as navigational links.',
    sources: [OAI],
  },
  {
    token: 'GPTBot',
    cls: 'training',
    what: "OpenAI's crawler for training its models. Independent of OAI-SearchBot.",
    effect: 'Blocking it keeps the site out of OpenAI model training.',
    sources: [OAI],
  },
  {
    token: 'ChatGPT-User',
    cls: 'user',
    what: 'Fetches a page when a person asks ChatGPT about it. OpenAI says robots.txt rules may not apply to it.',
    effect: 'OpenAI says robots.txt rules may not apply to it.',
    sources: [OAI],
  },
  {
    token: 'Claude-SearchBot',
    cls: 'search',
    what: "Anthropic's search crawler.",
    effect: "Blocking it may reduce your site's visibility and accuracy in user search results.",
    sources: [ANTHROPIC],
  },
  {
    token: 'ClaudeBot',
    cls: 'training',
    what: "Anthropic's crawler for model training.",
    effect: 'Blocking it keeps the site out of Anthropic model training.',
    sources: [ANTHROPIC],
  },
  {
    token: 'Claude-User',
    cls: 'user',
    what: 'Fetches a page when a person asks Claude about it.',
    effect: 'Blocking it may reduce visibility for user-directed web search.',
    sources: [ANTHROPIC],
  },
  {
    token: 'PerplexityBot',
    cls: 'search',
    what: "Perplexity's crawler, designed to surface and link websites in search results. It is not used to crawl content for AI foundation models.",
    effect: 'It surfaces and links websites in search results, so blocking it can keep the site out of Perplexity answers.',
    sources: ['https://docs.perplexity.ai/docs/resources/perplexity-crawlers'],
  },
  {
    token: 'Google-Extended',
    cls: 'training',
    what: 'A robots.txt control token only (no separate crawler): whether crawled content may train future Gemini models or be used for Gemini Apps and Vertex AI grounding. It does not affect inclusion in Google Search.',
    effect: 'Blocking it keeps the content out of Gemini training and grounding. It does not affect Google Search.',
    sources: [GOOGLE_CRAWLERS, 'https://www.seroundtable.com/google-extended-seo-36865.html'],
  },
  {
    token: 'Applebot-Extended',
    cls: 'training',
    what: 'A control token only: it does not crawl webpages. Pages that disallow it can still be included in search results, because Applebot does the search crawling.',
    effect: 'Blocking it keeps the content out of Apple model training.',
    sources: ['https://support.apple.com/en-us/119829'],
  },
  {
    token: 'CCBot',
    cls: 'training',
    what: "Common Crawl's crawler. Common Crawl publishes an open web archive that others can use.",
    effect: 'Blocking it keeps the site out of the Common Crawl archive.',
    sources: ['https://commoncrawl.org/ccbot'],
  },
  {
    token: 'Bingbot',
    cls: 'search',
    what: "Bing's crawler. Copilot uses Bing's search index.",
    effect: "Copilot uses Bing's search index, so blocking Bingbot can prevent use by Copilot. Bing lists blocking Bingbot as a practice to avoid.",
    sources: ['https://www2.bing.com/webmasters/help/Webmaster-Guidelines-30fba23a'],
  },
  {
    token: 'Googlebot',
    cls: 'search',
    what: "Google Search's crawler. Google says AI Overviews and AI Mode use the same crawling and indexing as Search.",
    effect: 'Google says AI Overviews and AI Mode use the same crawling and indexing as Search, so blocking Googlebot affects both.',
    sources: [
      GOOGLE_CRAWLERS,
      'https://searchengineland.com/google-says-normal-seo-works-for-ranking-in-ai-overviews-and-llms-txt-wont-be-used-459422',
    ],
  },
];
