import json
import os
import time

from block1 import merkle_root
from digital_signature import sign_message, verify_signature
from sha256 import sha_256
from transaction import Transaction
from wallet import address_of

CHAIN_FILE = "chain.json"
INITIAL_BALANCE = 100


def block_hash(block):
    data = {k: v for k, v in block.items() if k not in ("hash", "signature")}
    return sha_256(json.dumps(data, sort_keys=True))


def tx_root(txs):
    return merkle_root([json.dumps(tx, sort_keys=True) for tx in txs])


def apply_tx(tx, utxos):
    """Проверяет транзакцию и обновляет UTXO. При ошибке ValueError."""
    if tx["txid"] != Transaction.txid_of(tx):
        raise ValueError("Транзакция изменена")
    outputs = tx["outputs"]
    if any(type(o["amount"]) is not int or o["amount"] <= 0 for o in outputs):
        raise ValueError("Сумма должна быть положительной")
    keys = [item["utxo"] for item in tx["inputs"]]
    if tx["tx_type"] == "faucet":
        if keys or len(outputs) != 1 or outputs[0]["amount"] != INITIAL_BALANCE or outputs[0]["stake"]:
            raise ValueError("Неверный faucet")
    else:
        if not Transaction.check_signature(tx):
            raise ValueError("Неверная подпись")
        owner = address_of(tx["public_key"])
        if len(set(keys)) != len(keys):
            raise ValueError("Повтор входа")
        for key in keys:
            if key not in utxos or utxos[key]["address"] != owner or utxos[key]["stake"]:
                raise ValueError("Вход недоступен (уже потрачен или чужой)")
        if sum(utxos[k]["amount"] for k in keys) != sum(o["amount"] for o in outputs):
            raise ValueError("Суммы входов и выходов не совпадают")
        if any(o["stake"] and o["address"] != owner for o in outputs):
            raise ValueError("Нельзя делать стейк за другого")
    for key in keys:
        del utxos[key]
    for i, out in enumerate(outputs):
        utxos[f"{tx['txid']}:{i}"] = out


def choose_validator(previous_hash, utxos):
    """Proof of Stake: шанс пропорционален размеру стейка."""
    stakes = {}
    for u in utxos.values():
        if u["stake"]:
            stakes[u["address"]] = stakes.get(u["address"], 0) + u["amount"]
    if not stakes:
        return None
    ticket = int(sha_256(previous_hash), 16) % sum(stakes.values())
    for address in sorted(stakes):
        ticket -= stakes[address]
        if ticket < 0:
            return address


class Blockchain:
    def __init__(self, filename=CHAIN_FILE):
        self.filename = filename
        if os.path.exists(filename):
            with open(filename, encoding="utf-8") as f:
                data = json.load(f)
            self.blocks, self.pending = data["blocks"], data["pending"]
        else:
            genesis = {"index": 0, "previous_hash": "0" * 64, "timestamp": int(time.time()),
                       "validator": "GENESIS", "transactions": [], "merkle_root": tx_root([])}
            genesis["hash"] = block_hash(genesis)
            self.blocks, self.pending = [genesis], []
            self.save()

    def save(self):
        with open(self.filename, "w", encoding="utf-8") as f:
            json.dump({"blocks": self.blocks, "pending": self.pending}, f, indent=2)

    def utxos(self, include_pending=False):
        result = {}
        for block in self.blocks:
            for tx in block["transactions"]:
                apply_tx(tx, result)
        if include_pending:
            for tx in self.pending:
                apply_tx(tx, result)
        return result

    def balance(self, address, stake=False):
        return sum(u["amount"] for u in self.utxos().values()
                   if u["address"] == address and u["stake"] == stake)

    def add(self, tx):
        apply_tx(tx, self.utxos(include_pending=True))
        self.pending.append(tx)
        self.save()

    def faucet(self, wallet):
        everything = [t for b in self.blocks for t in b["transactions"]] + self.pending
        if any(t["tx_type"] == "faucet" and t["outputs"][0]["address"] == wallet.address for t in everything):
            raise ValueError("Начальный баланс уже выдавался")
        out = {"address": wallet.address, "amount": INITIAL_BALANCE, "stake": False}
        self.add(Transaction([], [out], "faucet").to_dict())

    def send(self, wallet, recipient, amount, stake=False):
        if amount <= 0:
            raise ValueError("Сумма должна быть положительной")
        inputs, total = [], 0
        for key, u in self.utxos(include_pending=True).items():
            if u["address"] == wallet.address and not u["stake"]:
                inputs.append({"utxo": key})
                total += u["amount"]
                if total >= amount:
                    break
        if total < amount:
            raise ValueError("Недостаточно средств (после faucet сначала создай блок)")
        outputs = [{"address": recipient, "amount": amount, "stake": stake}]
        if total > amount:
            outputs.append({"address": wallet.address, "amount": total - amount, "stake": False})
        tx = Transaction(inputs, outputs, "stake" if stake else "transfer", wallet.public_key)
        tx.sign(wallet.private_key)
        self.add(tx.to_dict())

    def forge(self, wallet):
        if not self.pending:
            raise ValueError("Нет транзакций")
        previous = self.blocks[-1]
        chosen = choose_validator(previous["hash"], self.utxos())
        # пока стейков нет, первый блок может создать любой
        if chosen and chosen != wallet.address:
            raise ValueError(f"Сейчас валидатор другой: {chosen}")
        block = {"index": len(self.blocks), "previous_hash": previous["hash"],
                 "timestamp": int(time.time()), "validator": wallet.address,
                 "public_key": list(wallet.public_key), "transactions": list(self.pending),
                 "merkle_root": tx_root(self.pending)}
        block["hash"] = block_hash(block)
        block["signature"] = sign_message(block["hash"], wallet.private_key)
        self.blocks.append(block)
        self.pending = []
        self.save()
        return block

    def verify_chain(self):
        utxos = {}
        try:
            if self.blocks[0]["hash"] != block_hash(self.blocks[0]):
                return False
            for previous, b in zip(self.blocks, self.blocks[1:]):
                chosen = choose_validator(previous["hash"], utxos)
                if (b["previous_hash"] != previous["hash"] or b["hash"] != block_hash(b)
                        or b["merkle_root"] != tx_root(b["transactions"])
                        or (chosen and chosen != b["validator"])
                        or address_of(b["public_key"]) != b["validator"]
                        or not verify_signature(b["hash"], b["signature"], b["public_key"])):
                    return False
                for tx in b["transactions"]:
                    apply_tx(tx, utxos)
        except (ValueError, KeyError):
            return False
        return True