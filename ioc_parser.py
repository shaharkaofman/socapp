import csv
import ipaddress
import re
from pathlib import Path


WHITELIST = {
    "google.com",
    "gmail.com",
    "microsoft.com",
    "azure.com",
    "office.com",
    "windows.net",
    "sharepoint.com",
}

TWO_PART_SUFFIXES = {
    "co.il",
    "org.il",
    "ac.il",
    "gov.il",
    "co.uk",
    "org.uk",
    "ac.uk",
    "gov.uk",
    "com.au",
    "net.au",
    "org.au",
}


def normalize_indicator(value):
    """Normalize common defanged IOC formats."""
    if value is None:
        return None

    value = str(value).strip()
    if not value:
        return None

    value = value.replace("[.]", ".")
    value = value.replace("[", "").replace("]", "")
    value = value.replace("hxxps://", "https://")
    value = value.replace("hxxp://", "http://")

    return value.strip()


def get_root_domain(domain):
    """Extract a root domain using the configured two-part suffix list."""
    if domain is None or not str(domain).strip():
        return None

    domain = str(domain).strip().rstrip(".")
    parts = [part for part in domain.split(".") if part]

    if len(parts) < 2:
        return domain

    last_two_parts = ".".join(parts[-2:])

    if len(parts) >= 3 and last_two_parts in TWO_PART_SUFFIXES:
        return ".".join(parts[-3:])

    return last_two_parts


def convert_to_elastic_query(values):
    """Create a sorted, unique Elastic OR query."""
    clean_values = sorted({
        str(value)
        for value in values
        if value is not None and str(value).strip()
    })

    escaped_values = [
        '"' + value.replace('"', r'\"') + '"'
        for value in clean_values
    ]

    return " OR ".join(escaped_values)


def parse_ioc_csv(csv_path):
    """
    Parse a CSV threat-intelligence feed.

    Returns categorized IOC lists, Elastic queries, and counts.
    The parsing rules intentionally mirror the original PowerShell parser.
    """
    path = Path(csv_path)

    if not path.is_file():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    try:
        with path.open("r", encoding="utf-8-sig", newline="") as csv_file:
            reader = csv.DictReader(csv_file)
            rows = list(reader)
    except (OSError, UnicodeError, csv.Error) as exc:
        raise ValueError(f"Unable to read the CSV file: {exc}") from exc

    urls = []
    domains = []
    emails = []
    sha256_values = []
    sha1_values = []
    ips = []

    for row in rows:
        # URLs
        url = normalize_indicator(row.get("url"))
        if url:
            urls.append(url)

        # Domains
        domain = normalize_indicator(row.get("domain"))
        if domain:
            domain = domain.lower().rstrip(".")
            root = get_root_domain(domain)

            if root:
                if domain in WHITELIST:
                    # Exact root domains on the whitelist are excluded.
                    pass
                elif root in WHITELIST:
                    # Preserve suspicious subdomains under whitelisted roots.
                    domains.append(domain)
                    emails.append(f"*@*{domain}")
                else:
                    # Reduce non-whitelisted domains to their root domain.
                    domains.append(root)
                    emails.append(f"*@*{root}")

        # Email identifiers
        email = normalize_indicator(row.get("emailIdentifier"))
        if email:
            email = email.lower()
            match = re.fullmatch(r"[^@\s]+@([^@\s]+)", email)

            if match:
                email_domain = match.group(1).lower().rstrip(".")
                root = get_root_domain(email_domain)

                if root:
                    if email_domain in WHITELIST or root in WHITELIST:
                        # Preserve complete email addresses for whitelisted providers.
                        emails.append(email)
                    else:
                        domains.append(root)
                        emails.append(f"*@*{root}")

        # SHA256
        sha256_value = normalize_indicator(row.get("sha256"))
        if sha256_value and re.fullmatch(r"[A-Fa-f0-9]{64}", sha256_value):
            sha256_values.append(sha256_value.lower())

        # SHA1
        sha1_value = normalize_indicator(row.get("sha1"))
        if sha1_value and re.fullmatch(r"[A-Fa-f0-9]{40}", sha1_value):
            sha1_values.append(sha1_value.lower())

        # IP addresses
        # Note: the original PowerShell code reads the "ip" column only.
        ip_value = normalize_indicator(row.get("ip"))
        if ip_value:
            try:
                ips.append(str(ipaddress.ip_address(ip_value)))
            except ValueError:
                pass

    # Remove empty values and duplicates, matching Sort-Object -Unique.
    urls = sorted(set(value for value in urls if value))
    domains = sorted(set(value for value in domains if value))
    emails = sorted(set(value for value in emails if value))
    sha256_values = sorted(set(value for value in sha256_values if value))
    sha1_values = sorted(set(value for value in sha1_values if value))
    ips = sorted(set(value for value in ips if value))

    # Domain query includes domains and full URLs.
    domain_and_url_indicators = sorted(set(domains + urls))
    domain_query = convert_to_elastic_query(domain_and_url_indicators)

    # IP query contains IP addresses only.
    ip_query = convert_to_elastic_query(ips)

    # SHA1 and SHA256 are intentionally excluded from both Elastic queries.
    return {
        "Urls": urls,
        "Domains": domains,
        "Emails": emails,
        "Sha256": sha256_values,
        "Sha1": sha1_values,
        "Ips": ips,
        "DomainQuery": domain_query,
        "IpQuery": ip_query,
        "UrlCount": len(urls),
        "DomainCount": len(domains),
        "EmailCount": len(emails),
        "IpCount": len(ips),
        "Sha256Count": len(sha256_values),
        "Sha1Count": len(sha1_values),
        # Preserved from the original PowerShell implementation:
        # Emails and hashes are not included in this total.
        "TotalIndicators": len(domains) + len(urls) + len(ips),
    }


if __name__ == "__main__":
    import json
    import sys

    if len(sys.argv) != 2:
        print("Usage: python ioc_parser.py <path-to-csv>")
        raise SystemExit(1)

    result = parse_ioc_csv(sys.argv[1])
    print(json.dumps(result, indent=4, ensure_ascii=False))
