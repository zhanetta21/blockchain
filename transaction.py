import json
import time

from digital_signature import sign_message, verify_signature
from sha256 import sha_256


class Transaction:
    def __init__(self, inputs, outputs, tx_type, public_key=None):
        self.inputs = inputs
        self.outputs = outputs
        self.tx_type = tx_type
        self.public_key = list(public_key) if public_key else None
        self.signature = None
        self.timestamp = time.time()

    def to_dict(self):
        data = dict(self.__dict__)
        data["txid"] = self.txid_of(data)
        return data

    @staticmethod
    def payload(data):
        body = {k: v for k, v in data.items() if k not in ("signature", "txid")}
        return json.dumps(body, sort_keys=True)

    @staticmethod
    def txid_of(data):
        return sha_256(Transaction.payload(data))

    def sign(self, private_key):
        self.signature = sign_message(self.payload(self.__dict__), private_key)

    @staticmethod
    def check_signature(data):
        if not data.get("signature") or not data.get("public_key"):
            return False
        return verify_signature(Transaction.payload(data), data["signature"], data["public_key"])