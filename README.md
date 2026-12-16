# Website Audit Toolkit

A free, local-first website checker that creates a PDF report for basic on-page SEO and link issues.

## Current MVP

- Checks page titles and meta descriptions.
- Finds images missing alternative text.
- Checks internal links for HTTP errors.
- Crawls up to a configurable number of pages on the same website.
- Exports a PDF summary.

This is an early testing tool, not a replacement for professional SEO software. It does not guarantee search rankings or diagnose every technical SEO issue.

## Requirements

- Python 3.10+
- Internet connection
- The packages in `requirements.txt`

## Run

```bash
python -m pip install -r requirements.txt
python audit.py https://example.com
```

Optional page limit:

```bash
python audit.py https://example.com --max-pages 10
```

The PDF is saved in the current folder.

## Safety and scope

- Only HTTP and HTTPS websites are accepted.
- Local, private, and reserved IP addresses are blocked.
- Crawling is restricted to the starting hostname.
- Redirect destinations are revalidated.
- The crawler uses a small delay and a page limit.
- Ask for permission before auditing a website you do not own or manage.

## Roadmap

1. Improve crawl coverage and error handling.
2. Add a simple browser interface.
3. Add accessibility and performance checks.
4. Test with volunteer website owners before considering paid features.

## License

MIT
