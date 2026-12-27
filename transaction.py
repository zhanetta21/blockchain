import json,time
from sha256 import sha_256
from digital_signature import sign_message, verify_signature
class Transaction:
    def __init__(self,inputs,outputs,sender_public_key=None,signature=None,tx_type=None):
        self.inputs = inputs
        self.outputs = outputs
        self.sender_public_key = sender_public_key
        self.signature = signature
        self.tx_type=tx_type
        self.timestamp = time.time()
    def payload(self):
        return json.dumps({
            'inputs': self.inputs,
            'outputs': self.outputs,
            'sender_public_key': self.sender_public_key,
            'tx_type': self.tx_type,
            'timestamp': self.timestamp
        }, sort_keys=True)
    def sign(self, private_key):
        self.signature = sign_message(self.payload(),private_key)
    def verify_signature(self):
        if self.signature is None or self.sender_public_key is None:
            return False
        return verify_signature(self.payload(), self.signature, self.sender_public_key)
    def to_dict(self):
        return {
            'inputs': self.inputs,
            'outputs': self.outputs,
            'sender_public_key': self.sender_public_key,
            'signature': self.signature,
            'tx_type': self.tx_type,
            'timestamp': self.timestamp
        }
 