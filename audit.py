#!/usr/bin/env python3
"""Local-first basic website SEO audit tool."""

from __future__ import annotations

import argparse
import ipaddress
import socket
import time
from collections import deque
from datetime import datetime, timezone
from urllib.parse import urldefrag, urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
)

USER_AGENT = "WebsiteAuditToolkit/0.1 (+local SEO audit; respectful crawler)"
TIMEOUT = 12
MAX_REDIRECTS = 5


def validate_public_url(url: str) -> str:
    """Accept only public HTTP(S) URLs; reject local/private destinations."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Only complete HTTP or HTTPS URLs are allowed.")
    if parsed.username or parsed.password:
        raise ValueError("URLs containing usernames or passwords are not allowed.")

    host = parsed.hostname.rstrip(".").lower()
    if host == "localhost" or host.endswith(".localhost") or host.endswith(".local"):
        raise ValueError("Local network destinations are not allowed.")

    try:
        addresses = {ipaddress.ip_address(host)}
    except ValueError:
        try:
            addresses = {
                ipaddress.ip_address(item[4][0])
                for item in socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
            }
        except socket.gaierror as exc:
            raise ValueError(f"Could not resolve hostname: {host}") from exc

    if not addresses:
        raise ValueError("Hostname did not resolve to an IP address.")
    for address in addresses:
        if not address.is_global:
            raise ValueError("Private, local, and reserved IP destinations are blocked.")
    return url


def safe_get(session: requests.Session, url: str) -> requests.Response:
    """Follow redirects manually so every destination is checked."""
    current = url
    for _ in range(MAX_REDIRECTS + 1):
        validate_public_url(current)
        response = session.get(
            current,
            timeout=TIMEOUT,
            allow_redirects=False,
            headers={"User-Agent": USER_AGENT},
        )
        if response.is_redirect or response.is_permanent_redirect:
            location = response.headers.get("Location")
            response.close()
            if not location:
                raise requests.RequestException("Redirect response had no Location.")
            current = urljoin(current, location)
            continue
        return response
    raise requests.RequestException("Too many redirects.")


def normalise_link(base: str, href: str) -> str | None:
    if not href:
        return None
    absolute = urldefrag(urljoin(base, href))[0]
    parsed = urlparse(absolute)
    if parsed.scheme not in ("http", "https"):
        return None
    return absolute


def audit(start_url: str, max_pages: int) -> dict:
    validate_public_url(start_url)
    start = urlparse(start_url)
    allowed_host = start.hostname.lower()
    queue = deque([start_url])
    queued = {start_url}
    visited = set()
    pages = []
    link_results = {}
    session = requests.Session()

    while queue and len(visited) < max_pages:
        url = queue.popleft()
        if url in visited:
            continue
        visited.add(url)

        try:
            response = safe_get(session, url)
            status = response.status_code
            final_url = response.url
            content_type = response.headers.get("Content-Type", "")
            if status >= 400:
                pages.append({"url": url, "status": status, "title": "", "description": "",
                              "missing_alt": 0, "error": f"HTTP {status}"})
                response.close()
                continue
            if "text/html" not in content_type.lower():
                response.close()
                continue
            html = response.text
            response.close()
        except Exception as exc:
            pages.append({"url": url, "status": "ERR", "title": "", "description": "",
                          "missing_alt": 0, "error": str(exc)[:180]})
            continue

        soup = BeautifulSoup(html, "html.parser")
        title_tag = soup.find("title")
        description_tag = soup.find("meta", attrs={"name": lambda value: value and value.lower() == "description"})
        title = title_tag.get_text(" ", strip=True) if title_tag else ""
        description = description_tag.get("content", "").strip() if description_tag else ""
        missing_alt = sum(1 for image in soup.find_all("img") if not image.get("alt", "").strip())

        pages.append({
            "url": final_url,
            "status": status,
            "title": title,
            "description": description,
            "missing_alt": missing_alt,
            "error": "",
        })

        for anchor in soup.find_all("a", href=True):
            target = normalise_link(final_url, anchor["href"])
            if not target:
                continue
            parsed_target = urlparse(target)
            if parsed_target.hostname and parsed_target.hostname.lower() == allowed_host:
                if target not in queued and len(queued) < max_pages * 10:
                    try:
                        validate_public_url(target)
                        queue.append(target)
                        queued.add(target)
                    except ValueError:
                        pass
                if target not in link_results:
                    try:
                        link_response = safe_get(session, target)
                        link_results[target] = link_response.status_code
                        link_response.close()
                    except Exception:
                        link_results[target] = "ERR"
            time.sleep(0.15)

    session.close()
    return {
        "start_url": start_url,
        "created": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "pages": pages,
        "links": link_results,
    }


def make_pdf(report: dict, output: str) -> None:
    styles = getSampleStyleSheet()
    story = [
        Paragraph("Website Audit Report", styles["Title"]),
        Paragraph(report["start_url"], styles["Normal"]),
        Paragraph(f"Generated: {report['created']}", styles["Normal"]),
        Spacer(1, 14),
    ]

    pages = report["pages"]
    link_errors = [(url, status) for url, status in report["links"].items()
                   if status == "ERR" or (isinstance(status, int) and status >= 400)]
    missing_titles = [p for p in pages if not p["title"]]
    missing_descriptions = [p for p in pages if not p["description"]]
    missing_alts = [p for p in pages if p["missing_alt"] > 0]

    summary = [
        ["Metric", "Finding"],
        ["HTML pages checked", str(len(pages))],
        ["Internal links checked", str(len(report["links"]))],
        ["Broken/error internal links", str(len(link_errors))],
        ["Pages missing a title", str(len(missing_titles))],
        ["Pages missing a meta description", str(len(missing_descriptions))],
        ["Pages with images missing alt text", str(len(missing_alts))],
    ]
    table = Table(summary, colWidths=[270, 170])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#26364A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D5DCE5")),
        ("PADDING", (0, 0), (-1, -1), 7),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.extend([table, Spacer(1, 18), Paragraph("Page details", styles["Heading2"])])

    for page in pages:
        story.append(Paragraph(page["url"], styles["Heading4"]))
        details = (
            f"HTTP status: {page['status']}<br/>"
            f"Title: {page['title'] or 'Missing'}<br/>"
            f"Meta description: {page['description'] or 'Missing'}<br/>"
            f"Images missing alt text: {page['missing_alt']}<br/>"
            f"Note: {page['error'] or '—'}"
        )
        story.append(Paragraph(details, styles["BodyText"]))
        story.append(Spacer(1, 8))

    if link_errors:
        story.append(Paragraph("Broken or unreachable internal links", styles["Heading2"]))
        for url, status in link_errors:
            story.append(Paragraph(f"{url} — {status}", styles["BodyText"]))

    story.extend([
        Spacer(1, 12),
        Paragraph(
            "This report checks a limited sample of on-page SEO signals. "
            "It is not a Google ranking score, a full technical SEO audit, or a guarantee "
            "of search performance. Review findings manually before making changes.",
            styles["Italic"],
        ),
    ])
    SimpleDocTemplate(output, pagesize=A4, title="Website Audit Report").build(story)


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a basic SEO audit PDF.")
    parser.add_argument("url", help="Website URL, e.g. https://example.com")
    parser.add_argument("--max-pages", type=int, default=10, help="Maximum HTML pages to crawl (1-30).")
    parser.add_argument("--output", default="website-audit-report.pdf", help="PDF output filename.")
    args = parser.parse_args()

    if not 1 <= args.max_pages <= 30:
        parser.error("--max-pages must be between 1 and 30.")

    try:
        report = audit(args.url, args.max_pages)
        make_pdf(report, args.output)
    except (ValueError, requests.RequestException) as exc:
        raise SystemExit(f"Audit could not be completed: {exc}")

    print(f"Checked {len(report['pages'])} pages.")
    print(f"PDF saved to: {args.output}")


if __name__ == "__main__":
    main()
