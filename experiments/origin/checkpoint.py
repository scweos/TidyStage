"""Optional isolated test chain. No RPC endpoint or external wallet."""

from eth_tester import EthereumTester, PyEVMBackend
from origin import encode, sha


def anchor(histories):
    test_chain = EthereumTester(backend=PyEVMBackend())
    account = test_chain.get_accounts()[0]
    result = {}
    for channel, history in histories.items():
        head = history[-1]["digest"]
        if head != sha(encode(history[-1]["event"])):
            raise ValueError("Inconsistent final event")
        tx = test_chain.send_transaction(
            {
                "from": account,
                "to": account,
                "value": 0,
                "gas": 50000,
                "data": "0x" + head,
            }
        )
        receipt = test_chain.get_transaction_receipt(tx)
        block = test_chain.get_block_by_hash(receipt["block_hash"])
        actual = test_chain.get_transaction_by_hash(tx)
        if not (
            receipt["status"] == 1
            and actual["data"] == "0x" + head
            and actual["from"] == account == actual["to"]
            and tx in block["transactions"]
            and test_chain.get_block_by_number(receipt["block_number"])["hash"]
            == block["hash"]
        ):
            raise RuntimeError("Local transaction could not be verified")
        result[channel] = {
            "environment": "ephemeral local PyEVM test only",
            "calldata": actual["data"],
            "block": block["number"],
            "tx": tx,
            "blockHash": block["hash"],
            "status": receipt["status"],
            "from": account,
        }
    return result
