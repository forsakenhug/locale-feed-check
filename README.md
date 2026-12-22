# Locale Feed Check

One read-only check for static sites with a separate RSS feed per language. It compares a built HTML page's RSS autodiscovery URL and the feed's exact multiset of item links against an explicit fixture. This catches accidentally pointing a translated page to the default feed, missing translations, unexpected items, and duplicates.

```sh
python locale_feed_check.py dist/pt/blog/index.html dist/pt/rss.xml --page-url https://example.test/pt/blog/ --feed-url https://example.test/pt/rss.xml --item https://example.test/pt/blog/um/
python -B -m unittest -v
```

Repeat `--item` for each expected absolute item URL; omit it only for an intentionally empty feed. Exit 0 means match, 1 means mismatch, 2 means input error. Paths and URLs are explicit, so this also works under a deployment prefix. It never fetches URLs, runs the site generator or changes files. Diagnostic output includes item URLs; keep output local when fixtures are not public.

Scope: RSS 2.0 autodiscovery in the HTML head and item links. Not an Atom reader or full RSS/schema validator; does not infer language, policy, redirects, or live reachability. Tested on synthetic build artifacts, not SiteTile's running application.

Case: [Tile #503](https://github.com/CVERInc/tile/issues/503).
