from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query, Request, status


def resolve_data_file() -> Path:
    base_dir = Path(__file__).resolve().parent
    candidates = (
        base_dir / "mock-data" / "customers.json",
        base_dir.parent / "mock-data" / "customers.json",
    )

    for candidate in candidates:
        if candidate.exists():
            return candidate

    raise FileNotFoundError("customers.json not found in expected mock-data locations")


DATA_FILE = resolve_data_file()

app = FastAPI(
    title="AgentCore Customer Adapter",
    version="0.1.0",
    description=(
        "Thin REST adapter for demonstrating Bedrock AgentCore Gateway + Datadog "
        "without building a custom MCP server."
    ),
)


def load_customers() -> dict[str, Any]:
    with DATA_FILE.open("r", encoding="utf-8") as fp:
        payload = json.load(fp)
    return {customer["customerId"]: customer for customer in payload["customers"]}


def api_key_required() -> bool:
    return os.getenv("REST_ADAPTER_REQUIRE_API_KEY", "0").lower() in {"1", "true", "yes", "on"}


def validate_api_key(request: Request) -> None:
    if not api_key_required():
        return

    header_name = os.getenv("REST_ADAPTER_API_KEY_HEADER_NAME", "x-api-key").lower()
    expected_api_key = os.getenv("REST_ADAPTER_API_KEY")
    if not expected_api_key:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="REST adapter API key protection is enabled but no REST_ADAPTER_API_KEY is configured.",
        )

    presented_api_key = request.headers.get(header_name)
    if presented_api_key != expected_api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")


@app.get("/ping")
def ping() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/customers/{customer_id}")
def get_customer(customer_id: str) -> dict[str, Any]:
    customers = load_customers()
    customer = customers.get(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail=f"Customer '{customer_id}' not found")

    return {
        "customerId": customer["customerId"],
        "name": customer["name"],
        "segment": customer["segment"],
        "owner": customer["owner"],
        "status": customer["status"],
        "lastContactedAt": customer["lastContactedAt"],
        "riskLevel": customer["riskLevel"],
        "openIssues": customer["openIssues"],
    }


@app.get("/customers/{customer_id}/contracts")
def get_contracts(customer_id: str) -> dict[str, Any]:
    customers = load_customers()
    customer = customers.get(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail=f"Customer '{customer_id}' not found")

    return {
        "customerId": customer_id,
        "contracts": customer["contracts"],
    }


@app.get("/customers/{customer_id}/summary")
def get_customer_summary(
    customer_id: str,
    include_orders: bool = Query(True),
    include_issues: bool = Query(True),
    _: None = Depends(validate_api_key),
) -> dict[str, Any]:
    customers = load_customers()
    customer = customers.get(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail=f"Customer '{customer_id}' not found")

    summary: dict[str, Any] = {
        "customerId": customer["customerId"],
        "name": customer["name"],
        "owner": customer["owner"],
        "contractStatus": customer["contracts"][0]["status"] if customer["contracts"] else "NONE",
        "renewalDate": customer["contracts"][0]["renewalDate"] if customer["contracts"] else None,
    }

    if include_orders:
        summary["recentOrders"] = customer["recentOrders"]

    if include_issues:
        summary["openIssues"] = customer["openIssues"]
        summary["latestIssueSummary"] = customer["latestIssueSummary"]

    return summary
