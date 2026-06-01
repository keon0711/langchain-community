import json
from typing import Any, Dict, Optional

import pytest

from langchain_community.tools.rustchain import RustChainAPIWrapper, RustChainTool


class FakeRustChainAPIWrapper(RustChainAPIWrapper):
    def _get_json(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Any:
        if url.endswith("/wallet/balance"):
            assert params == {"miner_id": "keon0711"}
            return {"amount_rtc": 0.097289}
        if url.endswith("/health"):
            return {"ok": True}
        if url.endswith("/epoch"):
            return {"epoch": 179}
        if "api.github.com/search/issues" in url:
            assert params is not None
            assert "repo:Scottcjn/rustchain-bounties" in params["q"]
            return {
                "items": [
                    {
                        "number": 3074,
                        "title": "[AGENT-BOUNTY: 25 RTC] Integrate RustChain",
                        "html_url": "https://github.com/Scottcjn/rustchain-bounties/issues/3074",
                        "comments": 11,
                    },
                    {
                        "number": 1,
                        "title": "[Bounty Claim] Code reviews for PRs",
                        "html_url": "https://example.com",
                        "comments": 0,
                    },
                    {
                        "number": 2,
                        "title": "General discussion",
                        "html_url": "https://example.com/2",
                        "comments": 0,
                    },
                ]
            }
        raise AssertionError(url)


def test_wrapper_methods() -> None:
    wrapper = FakeRustChainAPIWrapper()

    assert wrapper.check_balance("keon0711") == 0.097289
    assert wrapper.get_node_health() == {"ok": True}
    assert wrapper.get_current_epoch() == {"epoch": 179}
    assert wrapper.list_bounties(limit=5) == [
        {
            "number": 3074,
            "title": "[AGENT-BOUNTY: 25 RTC] Integrate RustChain",
            "url": "https://github.com/Scottcjn/rustchain-bounties/issues/3074",
            "comments": 11,
        }
    ]


def test_tool_dispatch() -> None:
    tool = RustChainTool(api_wrapper=FakeRustChainAPIWrapper())

    balance = json.loads(
        tool.invoke({"action": "check_balance", "wallet_id": "keon0711"})
    )
    assert balance == {"balance_rtc": 0.097289, "wallet_id": "keon0711"}

    health = json.loads(tool.invoke({"action": "get_node_health"}))
    assert health == {"ok": True}


def test_tool_requires_wallet_for_balance() -> None:
    tool = RustChainTool(api_wrapper=FakeRustChainAPIWrapper())

    with pytest.raises(ValueError, match="wallet_id is required"):
        tool.invoke({"action": "check_balance"})
