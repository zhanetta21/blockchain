import json
import os
from rsa import generate_keypair
from sha256 import sha_256
WALLET_DIRS = "wallets"

def address_of(public_key):
    e, n = public_key
    return sha_256(f"{e}:{n}")[:40]
class Wallet:
    def __init__(self, name):
        os.makedirs(WALLET_DIRS, exist_ok=True)
        path = os.path.join(WALLET_DIRS, name + ".json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                keys = json.load(f)
        else:
            keys = generate_keypair()
            with open(path, "w", encoding="utf-8") as f:
                json.dump(keys, f)  # учебный проект: ключ без шифрования
        self.name = name
        self.public_key = tuple(keys["public"])
        self.private_key = tuple(keys["private"])
        self.address = address_of(self.public_key)