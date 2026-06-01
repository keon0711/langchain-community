"""Tool for querying RustChain public network and bounty state."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Literal, Optional, Type

from langchain_core.callbacks import CallbackManagerForToolRun
from langchain_core.tools import BaseTool
from pydantic import BaseModel, ConfigDict, Field


class RustChainToolInput(BaseModel):
    """Input for the RustChain tool."""

    action: Literal[
        "check_balance",
        "list_bounties",
        "get_node_health",
        "get_current_epoch",
    ] = Field(description="RustChain operation to run")
    wallet_id: Optional[str] = Field(
        default=None,
        description="Wallet, miner_id, or GitHub-style payout identifier",
    )
    limit: int = Field(default=10, ge=1, le=100, description="Maximum bounties to list")


class RustChainAPIWrapper:
    """Small read-only client for RustChain and RustChain bounty discovery."""

    def __init__(
        self,
        base_url: str = "https://rustchain.org",
        bounty_repo: str = "Scottcjn/rustchain-bounties",
        timeout: int = 10,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.bounty_repo = bounty_repo
        self.timeout = timeout

    def _get_json(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Any:
        query = ""
        if params:
            query = "?" + urllib.parse.urlencode(params)
        request = urllib.request.Request(
            f"{url}{query}",
            headers={"User-Agent": "langchain-community-rustchain/1.0"},
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            return json.loads(response.read().decode("utf-8"))

    def _rustchain_get(
        self,
        path: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Any:
        return self._get_json(f"{self.base_url}{path}", params)

    def check_balance(self, wallet_id: str) -> float:
        """Return the spendable RTC balance for a wallet or miner identifier."""
        payload = self._rustchain_get("/wallet/balance", {"miner_id": wallet_id})
        for key in ("amount_rtc", "balance", "amount"):
            if key in payload:
                return float(payload[key])
        return 0.0

    def get_node_health(self) -> Dict[str, Any]:
        """Return RustChain public node health."""
        return dict(self._rustchain_get("/health"))

    def get_current_epoch(self) -> Dict[str, Any]:
        """Return current RustChain epoch information."""
        return dict(self._rustchain_get("/epoch"))

    def list_bounties(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Return open RustChain bounty issues from GitHub's public API."""
        repo = self.bounty_repo
        search = self._get_json(
            "https://api.github.com/search/issues",
            {
                "q": f"repo:{repo} is:issue is:open bounty in:title",
                "per_page": 100,
                "sort": "created",
                "order": "asc",
            },
        )
        issues = search.get("items", []) if isinstance(search, dict) else []
        bounties = []
        for issue in issues:
            if "pull_request" in issue:
                continue
            title = issue.get("title", "")
            title_lower = title.lower()
            if "bounty" not in title_lower:
                continue
            if any(
                excluded in title_lower
                for excluded in (
                    "bounty claim",
                    "[claim]",
                    "claim:",
                    "canonical wallet",
                    "transfer request",
                    "payout request",
                )
            ):
                continue
            bounties.append(
                {
                    "number": issue.get("number"),
                    "title": title,
                    "url": issue.get("html_url"),
                    "comments": issue.get("comments", 0),
                }
            )
            if len(bounties) >= min(max(int(limit), 1), 100):
                break
        return bounties


class RustChainTool(BaseTool):
    """Read-only RustChain tool for LangChain agents.

    The tool can check wallet balance, list open bounty issues, read node
    health, and read current epoch information without API keys.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    name: str = "rustchain"
    description: str = (
        "Read-only RustChain tool. Use it to check an RTC wallet/miner balance, "
        "list open RustChain bounty issues, inspect node health, or get current "
        "epoch state from the public RustChain network."
    )
    args_schema: Type[BaseModel] = RustChainToolInput
    api_wrapper: RustChainAPIWrapper = Field(default_factory=RustChainAPIWrapper)

    def check_balance(self, wallet_id: str) -> float:
        """Return spendable RTC balance for a wallet or miner identifier."""
        return self.api_wrapper.check_balance(wallet_id)

    def list_bounties(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Return open RustChain bounty issues."""
        return self.api_wrapper.list_bounties(limit)

    def get_node_health(self) -> Dict[str, Any]:
        """Return RustChain public node health."""
        return self.api_wrapper.get_node_health()

    def get_current_epoch(self) -> Dict[str, Any]:
        """Return current RustChain epoch information."""
        return self.api_wrapper.get_current_epoch()

    def _run(
        self,
        action: str,
        wallet_id: Optional[str] = None,
        limit: int = 10,
        run_manager: Optional[CallbackManagerForToolRun] = None,
    ) -> str:
        """Use the RustChain tool."""
        if action == "check_balance":
            if not wallet_id:
                raise ValueError("wallet_id is required for check_balance")
            result: Any = {
                "wallet_id": wallet_id,
                "balance_rtc": self.check_balance(wallet_id),
            }
        elif action == "list_bounties":
            result = self.list_bounties(limit)
        elif action == "get_node_health":
            result = self.get_node_health()
        elif action == "get_current_epoch":
            result = self.get_current_epoch()
        else:
            raise ValueError(f"Unsupported RustChain action: {action}")
        return json.dumps(result, sort_keys=True)
