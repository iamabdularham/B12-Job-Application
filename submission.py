#!/usr/bin/env python3
"""
B12 Technical Application Challenge - Submission Script

This script constructs a signed JSON payload and POSTs it to the B12 application server.
It uses HMAC-SHA256 for signature generation with canonical JSON serialization.
"""

import hashlib
import hmac
import json
import os
import sys
from datetime import datetime, timezone

import requests

# =============================================================================
# Configuration
# =============================================================================

TARGET_URL = "https://b12.io/apply/submission"
SIGNING_SECRET = "hello-there-from-b12"

# Hardcoded applicant details
APPLICANT_NAME = "Abdul Arham"
APPLICANT_EMAIL = "abdularham20022003@gmail.com"
RESUME_LINK = "https://drive.google.com/file/d/1GQBXEyn4Ht81hpKUz_Mwua9v_2iot0Ax/view?usp=sharing"


def get_github_env_vars():
    """
    Retrieve GitHub Actions environment variables.
    
    Returns:
        tuple: (server_url, repository, run_id) or raises SystemExit on failure
    """
    server_url = os.environ.get("GITHUB_SERVER_URL")
    repository = os.environ.get("GITHUB_REPOSITORY")
    run_id = os.environ.get("GITHUB_RUN_ID")

    missing = []
    if not server_url:
        missing.append("GITHUB_SERVER_URL")
    if not repository:
        missing.append("GITHUB_REPOSITORY")
    if not run_id:
        missing.append("GITHUB_RUN_ID")

    if missing:
        print(f"❌ Error: Missing required environment variables: {', '.join(missing)}")
        print("   This script must be run within a GitHub Actions workflow.")
        sys.exit(1)

    return server_url, repository, run_id


def build_payload(server_url: str, repository: str, run_id: str) -> dict:
    """
    Build the JSON payload with all required fields.
    
    Args:
        server_url: GitHub server URL (e.g., https://github.com)
        repository: Repository in format owner/repo
        run_id: The GitHub Actions run ID
    
    Returns:
        dict: The payload dictionary
    """
    # Construct dynamic links
    repository_link = f"{server_url}/{repository}"
    action_run_link = f"{server_url}/{repository}/actions/runs/{run_id}"

    # Generate ISO 8601 timestamp in UTC
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    payload = {
        "name": APPLICANT_NAME,
        "email": APPLICANT_EMAIL,
        "resume_link": RESUME_LINK,
        "repository_link": repository_link,
        "action_run_link": action_run_link,
        "timestamp": timestamp,
    }

    return payload


def canonicalize_json(data: dict) -> bytes:
    """
    Create a canonical JSON representation.
    
    - Keys sorted alphabetically
    - No whitespace (compact format)
    - UTF-8 encoded
    
    Args:
        data: Dictionary to canonicalize
    
    Returns:
        bytes: Canonical JSON as UTF-8 bytes
    """
    canonical_string = json.dumps(
        data,
        sort_keys=True,
        separators=(',', ':'),
        ensure_ascii=False
    )
    return canonical_string.encode('utf-8')


def generate_signature(canonical_body: bytes, secret: str) -> str:
    """
    Generate HMAC-SHA256 signature for the canonical body.
    
    Args:
        canonical_body: The canonical JSON as bytes
        secret: The signing secret key
    
    Returns:
        str: Signature in format "sha256={hex_digest}"
    """
    hmac_obj = hmac.new(
        key=secret.encode('utf-8'),
        msg=canonical_body,
        digestmod=hashlib.sha256
    )
    hex_digest = hmac_obj.hexdigest()
    return f"sha256={hex_digest}"


def submit_payload(canonical_body: bytes, signature: str) -> requests.Response:
    """
    POST the signed payload to the B12 submission endpoint.
    
    Args:
        canonical_body: The canonical JSON body as bytes
        signature: The X-Signature-256 header value
    
    Returns:
        requests.Response: The server response
    """
    headers = {
        "Content-Type": "application/json",
        "X-Signature-256": signature,
    }

    response = requests.post(
        TARGET_URL,
        data=canonical_body,
        headers=headers,
        timeout=30
    )

    return response


def main():
    """Main execution flow."""
    print("=" * 60)
    print("B12 Technical Application Challenge - Submission")
    print("=" * 60)
    print()

    # Step 1: Get GitHub environment variables
    print("📋 Step 1: Reading GitHub Actions environment variables...")
    server_url, repository, run_id = get_github_env_vars()
    print(f"   ✓ Server URL: {server_url}")
    print(f"   ✓ Repository: {repository}")
    print(f"   ✓ Run ID: {run_id}")
    print()

    # Step 2: Build the payload
    print("📦 Step 2: Building payload...")
    payload = build_payload(server_url, repository, run_id)
    print(f"   ✓ Payload constructed with {len(payload)} fields")
    print()

    # Step 3: Canonicalize the JSON
    print("🔧 Step 3: Canonicalizing JSON...")
    canonical_body = canonicalize_json(payload)
    print(f"   ✓ Canonical body ({len(canonical_body)} bytes):")
    print(f"   {canonical_body.decode('utf-8')}")
    print()

    # Step 4: Generate signature
    print("🔐 Step 4: Generating HMAC-SHA256 signature...")
    signature = generate_signature(canonical_body, SIGNING_SECRET)
    print(f"   ✓ Signature: {signature}")
    print()

    # Step 5: Submit the payload
    print("🚀 Step 5: Submitting to B12...")
    print(f"   URL: {TARGET_URL}")
    print()

    try:
        response = submit_payload(canonical_body, signature)

        print("-" * 60)
        print(f"📡 Response Status: {response.status_code}")
        print("-" * 60)

        if response.status_code == 200:
            print("✅ SUCCESS!")
            print()
            
            try:
                response_json = response.json()
                
                if "receipt" in response_json:
                    print("=" * 60)
                    print("🎉 SUBMISSION RECEIPT")
                    print("=" * 60)
                    print()
                    print(response_json["receipt"])
                    print()
                    print("=" * 60)
                else:
                    print("⚠️  Response received but no 'receipt' field found.")
                    print("Full response JSON:")
                    print(json.dumps(response_json, indent=2))
                    
            except json.JSONDecodeError:
                print("⚠️  Response is not valid JSON:")
                print(response.text)
        else:
            print(f"❌ FAILED with status code: {response.status_code}")
            print()
            print("Response Headers:")
            for key, value in response.headers.items():
                print(f"   {key}: {value}")
            print()
            print("Response Body:")
            print(response.text)
            sys.exit(1)

    except requests.exceptions.Timeout:
        print("❌ Error: Request timed out after 30 seconds.")
        sys.exit(1)
    except requests.exceptions.ConnectionError as e:
        print(f"❌ Error: Could not connect to server: {e}")
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        print(f"❌ Error: Request failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
