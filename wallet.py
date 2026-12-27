import json
import os
from rsa import generate_keypair
WALLET_DIR="wallets"
class Wallet:
    def __init__(self, name, private_key, public_key):
        self.name = name
        self.private_key = tuple(private_key)
        self.public_key = tuple(public_key)
        self.adress = f"{self.public_key[0]}-{self.public_key[1]}"
        @classmethod
        def create(cls, name,bits=512):
            keys=generate_keypair(bits)
            wallet=cls(name,keys["public"],keys["private"])
            wallet.save()
            return wallet
        def save(self):
            os.makedirs(WALLET_DIR,exist_ok=True)
            path=os.path.join(WALLET_DIR,f"{self.name.lower()}.json")
            with open(path,"w",encoding="utf-8") as f:
                json.dump({"name":self.name,"public_key":list(self.public_key), "private_key":list(self.private_key), "address":self.address},f,indent=2)
        @classmethod
        def load(cls,name):
            path=os.path.join(WALLET_DIR,f"{name.lower()}.json")
            with open(path,encode="utf-8") as f:
                data=json.load(f)
            return cls(data["name"],data["public_key"],data["private_key"])
