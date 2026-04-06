from __future__ import annotations

import os
import re
import uuid
from typing import Any

import httpx
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
from botocore.session import Session as BotocoreSession
from ddtrace.llmobs import LLMObs
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field


DEFAULT_SUMMARY_URL_TEMPLATE = "http://127.0.0.1:8080/customers/{customer_id}/summary"
DEFAULT_GATEWAY_PROTOCOL_VERSION = "2025-06-18"
CUSTOMER_ID_RE = re.compile(r"\bCUST-\d{4}\b", re.IGNORECASE)


app = FastAPI(
    title="AgentCore Datadog Demo Agent App",
    version="0.1.0",
    description=(
        "Minimal agent app for demonstrating Datadog LLM Observability with a "
        "tool call that can later be switched from direct REST to AgentCore Gateway."
    ),
)


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1)
    customer_id: str | None = None
    session_id: str | None = None


class AskResponse(BaseModel):
    session_id: str
    customer_id: str
    tool_backend: str
    tool_url: str
    answer: str
    tool_result: dict[str, Any]


def get_tool_backend() -> str:
    return os.getenv("TOOL_BACKEND_MODE", "direct-rest")


def get_summary_url(customer_id: str) -> str:
    template = os.getenv("CUSTOMER_SUMMARY_URL_TEMPLATE", DEFAULT_SUMMARY_URL_TEMPLATE)
    return template.format(customer_id=customer_id)


def get_gateway_url() -> str:
    value = os.getenv("AGENTCORE_GATEWAY_URL")
    if not value:
        raise HTTPException(
            status_code=500,
            detail="AGENTCORE_GATEWAY_URL must be set when TOOL_BACKEND_MODE=agentcore-gateway.",
        )
    return value


def get_gateway_tool_name() -> str:
    value = os.getenv("AGENTCORE_GATEWAY_TOOL_NAME")
    if not value:
        raise HTTPException(
            status_code=500,
            detail="AGENTCORE_GATEWAY_TOOL_NAME must be set when TOOL_BACKEND_MODE=agentcore-gateway.",
        )
    return value


def get_gateway_region() -> str:
    return os.getenv("AWS_REGION") or os.getenv("AWS_DEFAULT_REGION") or "ap-northeast-2"


def get_gateway_protocol_version() -> str:
    return os.getenv("AGENTCORE_GATEWAY_PROTOCOL_VERSION", DEFAULT_GATEWAY_PROTOCOL_VERSION)


def get_tool_headers() -> dict[str, str]:
    name = os.getenv("TOOL_AUTH_HEADER_NAME")
    value = os.getenv("TOOL_AUTH_HEADER_VALUE")
    if name and value:
        return {name: value}
    return {}


def resolve_customer_id(question: str, explicit_customer_id: str | None) -> str:
    if explicit_customer_id:
        return explicit_customer_id.upper()

    match = CUSTOMER_ID_RE.search(question)
    if match:
        return match.group(0).upper()

    raise HTTPException(
        status_code=400,
        detail="No customer_id provided and no CUST-xxxx pattern was found in the question.",
    )


def build_answer(question: str, summary: dict[str, Any]) -> str:
    recent_orders = summary.get("recentOrders", [])
    order_count = len(recent_orders)
    issue_count = summary.get("openIssues", 0)
    latest_issue = summary.get("latestIssueSummary", "No open issues were reported.")

    return (
        f"{summary['name']} is currently {summary['contractStatus']} and owned by "
        f"{summary['owner']}. The next renewal date is {summary['renewalDate']}. "
        f"There are {issue_count} open issues and {order_count} recent orders in the summary. "
        f"Latest issue note: {latest_issue}"
    )


def sign_gateway_request(url: str, body: str, protocol_version: str | None = None) -> dict[str, str]:
    botocore_session = BotocoreSession()
    credentials = botocore_session.get_credentials()
    if credentials is None:
        raise HTTPException(status_code=500, detail="No AWS credentials available for AgentCore Gateway request.")

    frozen = credentials.get_frozen_credentials()
    headers: dict[str, str] = {"Content-Type": "application/json"}
    if protocol_version:
        headers["MCP-Protocol-Version"] = protocol_version

    aws_request = AWSRequest(method="POST", url=url, data=body.encode("utf-8"), headers=headers)
    SigV4Auth(frozen, "bedrock-agentcore", get_gateway_region()).add_auth(aws_request)
    return {key: value for key, value in aws_request.headers.items()}


def gateway_rpc_call(url: str, payload: dict[str, Any], protocol_version: str | None = None) -> dict[str, Any]:
    body = httpx.Request("POST", url, json=payload).content.decode("utf-8")
    headers = sign_gateway_request(url, body, protocol_version=protocol_version)

    with httpx.Client(timeout=float(os.getenv("TOOL_TIMEOUT_SECONDS", "10"))) as client:
        response = client.post(url, content=body, headers=headers)
        response.raise_for_status()
        if not response.content:
            return {}
        content_type = response.headers.get("content-type", "")
        if "application/json" not in content_type.lower():
            return {}
        return response.json()


def initialize_gateway_session(url: str) -> None:
    protocol_version = get_gateway_protocol_version()
    initialize_payload = {
        "jsonrpc": "2.0",
        "id": f"init-{uuid.uuid4()}",
        "method": "initialize",
        "params": {
            "protocolVersion": protocol_version,
            "capabilities": {},
            "clientInfo": {"name": "agentcore-datadog-poc-agent", "version": "0.1.0"},
        },
    }
    gateway_rpc_call(url, initialize_payload)

    initialized_payload = {"jsonrpc": "2.0", "method": "notifications/initialized"}
    gateway_rpc_call(url, initialized_payload, protocol_version=protocol_version)


def fetch_customer_summary_via_gateway(customer_id: str) -> tuple[str, dict[str, Any]]:
    gateway_url = get_gateway_url()
    tool_name = get_gateway_tool_name()
    protocol_version = get_gateway_protocol_version()

    initialize_gateway_session(gateway_url)
    call_payload = {
        "jsonrpc": "2.0",
        "id": f"call-{uuid.uuid4()}",
        "method": "tools/call",
        "params": {
            "name": tool_name,
            "arguments": {
                "customerId": customer_id,
                "include_orders": True,
                "include_issues": True,
            },
        },
    }
    rpc_result = gateway_rpc_call(gateway_url, call_payload, protocol_version=protocol_version)
    result = rpc_result.get("result", {})
    if result.get("isError"):
        raise HTTPException(status_code=502, detail=f"Gateway tool call failed: {result}")

    content = result.get("content", [])
    if not content:
        raise HTTPException(status_code=502, detail="Gateway tool call returned no content.")

    first_item = content[0]
    text = first_item.get("text")
    if not text:
        raise HTTPException(status_code=502, detail=f"Gateway tool call returned unexpected content: {content}")

    try:
        tool_result = httpx.Response(200, content=text).json()
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=f"Gateway tool content was not valid JSON: {text}") from exc

    return f"{gateway_url}#{tool_name}", tool_result


def fetch_customer_summary(customer_id: str) -> tuple[str, dict[str, Any]]:
    if get_tool_backend() == "agentcore-gateway":
        return fetch_customer_summary_via_gateway(customer_id)

    tool_url = get_summary_url(customer_id)
    headers = get_tool_headers()
    timeout = float(os.getenv("TOOL_TIMEOUT_SECONDS", "10"))

    with httpx.Client(timeout=timeout) as client:
        response = client.get(tool_url, headers=headers)
        response.raise_for_status()
        return tool_url, response.json()


@app.get("/ping")
def ping() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest) -> AskResponse:
    session_id = request.session_id or str(uuid.uuid4())
    customer_id = resolve_customer_id(request.question, request.customer_id)
    tool_backend = get_tool_backend()

    with LLMObs.workflow(
        name="customer_support_workflow",
        session_id=session_id,
        ml_app=os.getenv("DD_LLMOBS_ML_APP"),
    ) as workflow_span:
        LLMObs.annotate(
            span=workflow_span,
            input_data={"question": request.question, "customer_id": customer_id},
            metadata={"tool_backend": tool_backend},
        )

        with LLMObs.agent(
            name="customer_support_agent",
            session_id=session_id,
            ml_app=os.getenv("DD_LLMOBS_ML_APP"),
        ) as agent_span:
            LLMObs.annotate(
                span=agent_span,
                input_data={"question": request.question, "customer_id": customer_id},
                metadata={"tool_backend": tool_backend},
            )

            tool_span_name = (
                "agentcore_gateway_customer_summary"
                if tool_backend == "agentcore-gateway"
                else "direct_rest_customer_summary"
            )
            with LLMObs.tool(
                name=tool_span_name,
                session_id=session_id,
                ml_app=os.getenv("DD_LLMOBS_ML_APP"),
            ) as tool_span:
                LLMObs.annotate(
                    span=tool_span,
                    input_data={"customer_id": customer_id},
                    metadata={"tool_backend": tool_backend},
                )
                try:
                    tool_url, tool_result = fetch_customer_summary(customer_id)
                except httpx.HTTPError as exc:
                    LLMObs.annotate(
                        span=tool_span,
                        output_data={"error": str(exc)},
                        metadata={"tool_url": get_summary_url(customer_id)},
                    )
                    raise HTTPException(status_code=502, detail=f"Tool request failed: {exc}") from exc

                LLMObs.annotate(
                    span=tool_span,
                    output_data=tool_result,
                    metadata={"tool_url": tool_url},
                )

            with LLMObs.llm(
                name="answer_synthesizer",
                model_name=os.getenv("DEMO_MODEL_NAME", "demo-synthesizer"),
                model_provider=os.getenv("DEMO_MODEL_PROVIDER", "custom"),
                session_id=session_id,
                ml_app=os.getenv("DD_LLMOBS_ML_APP"),
            ) as llm_span:
                answer = build_answer(request.question, tool_result)
                LLMObs.annotate(
                    span=llm_span,
                    prompt={
                        "question": request.question,
                        "tool_result": tool_result,
                    },
                    output_data={"answer": answer},
                    metadata={"note": "This PoC uses deterministic answer synthesis instead of a live model call."},
                )

            LLMObs.annotate(
                span=agent_span,
                output_data={"answer": answer, "tool_result": tool_result},
                metadata={"tool_url": tool_url},
            )

        LLMObs.annotate(
            span=workflow_span,
            output_data={"answer": answer, "customer_id": customer_id},
            metadata={"tool_backend": tool_backend, "tool_url": tool_url},
        )

    return AskResponse(
        session_id=session_id,
        customer_id=customer_id,
        tool_backend=tool_backend,
        tool_url=tool_url,
        answer=answer,
        tool_result=tool_result,
    )
