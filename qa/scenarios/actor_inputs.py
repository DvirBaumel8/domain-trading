"""One local-run input per Apify actor (against the fakes). min_items = rows the dataset must hold; must_have = keys present on row 1."""
SITE = "http://acme-dental.qa-sites.test"
ACTORS = {
    "bulk-domain-availability-checker": {"input": {"domains": ["avail-qa-one.com", "taken-qa-two.com", "avail-qa-three.net"]}, "min_items": 3},
    "rapidapi-bulk-domain-availability-checker": {"input": {"domains": ["avail-qa-one.com", "taken-qa-two.com"]}, "min_items": 2},
    "bulk-dns-email-auth-checker": {"input": {"domains": ["example.com", "taken-qa-two.org"]}, "min_items": 2},
    "rapidapi-bulk-dns-email-auth-checker": {"input": {"domains": ["example.com", "taken-qa-two.org"]}, "min_items": 2},
    "domain-checkup-report": {"input": {"domains": ["example.com"], "fetchLandingPage": False}, "min_items": 1},
    "wayback-domain-history": {"input": {"domains": ["example.com"]}, "min_items": 1},
    "sitemap-url-extractor": {"input": {"startUrls": [{"url": SITE + "/sitemap.xml"}]}, "min_items": 5},
    "rapidapi-sitemap-url-extractor": {"input": {"startUrls": [{"url": SITE + "/sitemap.xml"}]}, "min_items": 5},
    "broken-link-auditor": {"input": {"startUrls": [{"url": SITE + "/"}], "maxPages": 10, "maxDepth": 1, "respectRobots": False}, "min_items": 1},
    "bulk-pagespeed-checker": {"input": {"urls": [SITE + "/"], "strategies": ["mobile"], "apiKey": "qa-fake-pagespeed-key"}, "min_items": 1},
    "ai-brand-mention-check": {"input": {"brand": "Acme Dental", "domain": "acme-dental.qa-sites.test", "category": "dentist", "promptCount": 2}, "min_items": 1},
    "podcast-transcriber": {"input": {"sources": ["http://pod.qa-sites.test/feed.xml"], "maxEpisodesPerFeed": 1, "confirmRights": True}, "min_items": 1},
}
