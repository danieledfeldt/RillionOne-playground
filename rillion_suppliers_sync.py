#!/usr/bin/env python3
"""
Send suppliers to Rillion One API (v3) using XML + HTTP Basic Auth.

Examples:
  # XML input (already in Rillion format)
  python rillion_suppliers_sync.py --input suppliers.xml

Credentials and environment are loaded from .env (or --env-file).
"""

from __future__ import annotations

import argparse
import base64
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

DEFAULT_BASE_URL = "https://eu2.rillionone.com"
DEFAULT_ORG_ID = "test1234"
DEFAULT_ENV_FILE = ".env"


def _auth_headers(username: str, password: str) -> dict[str, str]:
    token = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
    return {
        "Authorization": f"Basic {token}",
        "Accept": "application/xml",
        # Cloudflare in front of this API accepts curl-style requests reliably.
        "User-Agent": "curl/8.7.1",
    }


def send_suppliers(
    base_url: str,
    org_id: str,
    username: str,
    password: str,
    xml_body: str,
    omit_cdata: bool = True,
) -> str:
    base = base_url.rstrip("/")
    omit = "true" if omit_cdata else "false"
    url = f"{base}/api/v3/organizations/{org_id}/suppliers?omitCdata={omit}"

    req = urllib.request.Request(
        url=url,
        data=xml_body.encode("utf-8"),
        method="PUT",
        headers={
            **_auth_headers(username, password),
            "Content-Type": "text/xml;charset=UTF-8",
        },
    )

    with urllib.request.urlopen(req, timeout=30) as resp:
        response_data = resp.read().decode("utf-8", errors="replace")
        return response_data


def fetch_resource(
    base_url: str,
    org_id: str,
    username: str,
    password: str,
    resource: str,
    omit_cdata: bool = True,
    limit: int = 100,
) -> str:
    base = base_url.rstrip("/")
    query = {"omitCdata": "true" if omit_cdata else "false"}
    if resource == "invoices":
        query["limit"] = str(limit)
    query_string = urllib.parse.urlencode(query)
    url = f"{base}/api/v3/organizations/{org_id}/{resource}?{query_string}"

    req = urllib.request.Request(
        url=url,
        method="GET",
        headers=_auth_headers(username, password),
    )

    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")


def load_xml_input(path: str) -> str:
    with open(path, "r", encoding="utf-8") as fh:
        xml_body = fh.read().strip()

    if not xml_body:
        raise ValueError("Input XML file is empty.")

    try:
        root = ET.fromstring(xml_body)
    except ET.ParseError as exc:
        raise ValueError(f"Invalid XML: {exc}") from exc

    if root.tag != "Suppliers":
        raise ValueError("XML root element must be <Suppliers>.")

    return xml_body


def load_dotenv(path: str | None) -> dict[str, str]:
    if not path or not os.path.exists(path):
        return {}
    values: dict[str, str] = {}
    with open(path, "r", encoding="utf-8") as fh:
        for raw_line in fh:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip("'").strip('"')
            if key:
                values[key] = value
    return values


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Rillion One helper: send suppliers or fetch resources."
    )
    parser.add_argument(
        "--action",
        choices=["put-suppliers", "get-invoices", "get-suppliers"],
        default="put-suppliers",
        help="Action to run (default: put-suppliers)",
    )
    parser.add_argument(
        "--env-file",
        default=DEFAULT_ENV_FILE,
        help=f"Optional .env file path (default: {DEFAULT_ENV_FILE})",
    )
    parser.add_argument("--input", help="Path to supplier input file (.xml)")
    parser.add_argument(
        "--omit-cdata",
        action="store_true",
        default=True,
        help="Set omitCdata=true (default)",
    )
    parser.add_argument(
        "--keep-cdata",
        action="store_true",
        help="Set omitCdata=false",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print generated XML and skip API call",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=1,
        help="Max invoices when action=get-invoices (default: 1)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        env_file_values = load_dotenv(args.env_file)

        base_url = (
            os.getenv("RILLION_BASE_URL")
            or env_file_values.get("RILLION_BASE_URL")
            or DEFAULT_BASE_URL
        )
        org_id = (
            os.getenv("RILLION_ORG_ID")
            or env_file_values.get("RILLION_ORG_ID")
            or DEFAULT_ORG_ID
        )
        username = (
            os.getenv("RILLION_USERNAME")
            or env_file_values.get("RILLION_USERNAME")
        )
        password = (
            os.getenv("RILLION_PASSWORD")
            or env_file_values.get("RILLION_PASSWORD")
        )

        if not username or not password:
            raise ValueError(
                "Missing credentials. Set RILLION_USERNAME and RILLION_PASSWORD in .env."
            )

        if args.action == "put-suppliers":
            if not args.input:
                raise ValueError("--input is required for action=put-suppliers.")

            _, ext = os.path.splitext(args.input.lower())
            if ext != ".xml":
                raise ValueError("Unsupported input file extension. Use .xml.")
            xml_body = load_xml_input(args.input)

            if args.dry_run:
                print(xml_body)
                return 0

            response = send_suppliers(
                base_url=base_url,
                org_id=org_id,
                username=username,
                password=password,
                xml_body=xml_body,
                omit_cdata=(False if args.keep_cdata else args.omit_cdata),
            )
            print(response if response else "Suppliers sent successfully (empty response body).")
            return 0

        if args.action == "get-invoices":
            response = fetch_resource(
                base_url=base_url,
                org_id=org_id,
                username=username,
                password=password,
                resource="invoices",
                omit_cdata=(False if args.keep_cdata else args.omit_cdata),
                limit=max(1, args.limit),
            )
            print(response)
            return 0

        if args.action == "get-suppliers":
            response = fetch_resource(
                base_url=base_url,
                org_id=org_id,
                username=username,
                password=password,
                resource="suppliers",
                omit_cdata=(False if args.keep_cdata else args.omit_cdata),
            )
            print(response)
            return 0

        raise ValueError(f"Unsupported action: {args.action}")

    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        print(f"HTTP error {exc.code}: {exc.reason}", file=sys.stderr)
        if body:
            print(body, file=sys.stderr)
        return 1
    except urllib.error.URLError as exc:
        print(f"Network error: {exc.reason}", file=sys.stderr)
        return 1
    except Exception as exc:  # pylint: disable=broad-except
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
