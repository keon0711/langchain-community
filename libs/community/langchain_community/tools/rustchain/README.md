# RustChain LangChain Tool

`RustChainTool` is a read-only LangChain tool for the public RustChain network.
It does not require API keys and does not sign or send transactions.

## Usage

```python
from langchain_community.tools.rustchain import RustChainTool

tool = RustChainTool()

health = tool.invoke({"action": "get_node_health"})
epoch = tool.invoke({"action": "get_current_epoch"})
balance = tool.invoke({
    "action": "check_balance",
    "wallet_id": "RTC1410e82d545ce0b3ffd21ca83e2465a8f2c3a64e",
})
bounties = tool.invoke({"action": "list_bounties", "limit": 5})
```

The companion wrapper also exposes direct Python methods:

```python
tool.check_balance("keon0711")
tool.list_bounties(limit=10)
tool.get_node_health()
tool.get_current_epoch()
```

This integration was added for the RustChain bounty:
https://github.com/Scottcjn/rustchain-bounties/issues/3074

