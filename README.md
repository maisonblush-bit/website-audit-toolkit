# Website Audit Toolkit

A free, local-first website checker that creates a PDF report for basic on-page SEO and internal-link issues.

## Current MVP

- Checks page titles and meta descriptions.
- Counts images missing alternative text.
- Checks a capped sample of internal links for HTTP errors.
- Crawls up to 30 HTML pages on the starting hostname.
- Exports a PDF summary and page details.

This is an early testing tool, not a replacement for professional SEO software. It does not guarantee search rankings or diagnose every technical SEO issue.

## Requirements

- Python 3.10+
- Internet connection
- Packages listed in `requirements.txt`

## Run

```bash
python -m pip install -r requirements.txt
python audit.py https://example.com
```

Optional limits:

```bash
python audit.py https://example.com --max-pages 10 --max-links 100
```

The PDF is saved in the current folder by default. Change the path with `--output report.pdf`.

## Tests

Run the automated tests with:

```bash
python -m unittest discover -s tests -v
```

## Safety and scope

- Use only on websites you own or have permission to test.
- Only HTTP and HTTPS URLs are accepted.
- Local, private, and reserved IP addresses are rejected during URL validation and redirect handling.
- Crawling stays on the starting hostname.
- Redirects are followed manually and each destination is revalidated.
- Responses are limited to 2 MB each; link checks are capped at 100 by default.
- This is a local CLI tool, not a public scanning service. DNS is resolved for validation separately from the HTTP connection, so this version does not provide a complete defence against DNS rebinding. Do not expose it as an unrestricted public URL-scanning endpoint.

## License

MIT
