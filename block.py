from block1 import merkle_root


class Blockchain:
    def __init__(self, filename=CHAIN_FILE):
        self.filename = filename
        self.blocks = []
        self.pending = []
        self.utxos = {}
        if os.path.exists(filename):
            self.load()
        else:
            self.create_genesis()
            self.save()

    def create_genesis(self):
        self.blocks = [
            {
                "index": 0,
                "previous_hash": "0" * 64,
                "timestamp": int(time.time()),
                "validator": "GENESIS",
                "transactions": [],
                "merkle_root": merkle_root([]),
                "nonce": 0,
                "hash": "",
            }
        ]
        self.blocks[0]["hash"] = self.block_hash(self.blocks[0])
        self.utxos = {}

    def block_hash(self, block):
        data = {k: v for k, v in block.items() if k != "hash"}
        return sha_256(json.dumps(data, sort_keys=True, separators=(",", ":")))

    def load(self):
        with open(self.filename, encoding="utf-8") as f:
            data = json.load(f)
        self.blocks = data["blocks"]
        self.pending = data.get("pending", [])
        self.rebuild_utxos()

    def save(self):
        with open(self.filename, "w", encoding="utf-8") as f:
            json.dump({"blocks": self.blocks, "pending": self.pending}, f, indent=2)

    def rebuild_utxos(self):
        self.utxos = {}
        for block in self.blocks[1:]:
            for tx in block["transactions"]:
                self.apply_transaction_dict(tx)

    def apply_transaction_dict(self, tx):
        for item in tx["inputs"]:
            self.utxos.pop(item["utxo"], None)
        txid = tx["txid"]
        for i, out in enumerate(tx["outputs"]):
            self.utxos[f"{txid}:{i}"] = out

    def create_account(self, wallet):
        tx = Transaction(
            [],
            [{"address": wallet.address, "amount": initial_balance}],
            tx_type="faucet",
        )
        self.pending.append(tx.to_dict())
        self.save()
        return tx.txid()

    def balance(self, address):
        balance = 0
        for utxo in self.utxos.values():
            if utxo["address"] == address:
                balance += utxo["amount"]
        return balance
    def transfer(self, sender_wallet, recipient_address, amount):
        if self.balance(sender_wallet.address) < amount:
            raise ValueError("Insufficient balance")
        tx = Transaction.create_transaction(
            sender_wallet, recipient_address, amount, self.utxos
        )
        self.pending.append(tx.to_dict())
        self.save()
        return tx.txid()
    def validate_tx(self, tx, working_utxos):
        if tx["tx_type"] == "faucet":
            return not tx["inputs"] and all(
                o["amount"] == initial_balance for o in tx["outputs"]
            )
        if not tx.get("signature"):
            return False
        # Verify signature and inputs
        # This is a placeholder; actual implementation would require cryptographic verification
        return True
    def stake(self, wallet, amount):
        if self.balance(wallet.address) < amount:
            raise ValueError("Insufficient balance to stake")
        # Create a staking transaction
        tx = Transaction.create_stake_transaction(wallet, amount)
        self.pending.append(tx.to_dict())
        self.save()
        return tx.txid()
    def choose_validator(self):
        # Placeholder for validator selection logic
        # In a real implementation, this could be based on stake, random selection, etc.
        if not self.blocks:
            return None
        return self.blocks[-1]["validator"]
    def forge_block(self, validator_wallet):
        if self.choose_validator() != validator_wallet.address:
            raise ValueError("This wallet is not the chosen validator")
        # Create a new block with pending transactions
        new_block = {
            "index": len(self.blocks),
            "previous_hash": self.blocks[-1]["hash"],
            "timestamp": int(time.time()),
            "validator": validator_wallet.address,
            "transactions": self.pending.copy(),
            "merkle_root": merkle_root(self.pending),
            "nonce": 0,
            "hash": "",
        }
        new_block["hash"] = self.block_hash(new_block)
        self.blocks.append(new_block)
        self.pending.clear()
        self.save()
        return new_block
    def verify_chain(self):
        for i in range(1, len(self.blocks)):
            current = self.blocks[i]
            previous = self.blocks[i - 1]
            if current["previous_hash"] != previous["hash"]:
                return False
            if current["hash"] != self.block_hash(current):
                return False
        return True