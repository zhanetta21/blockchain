import argparse
import json
import time
# Task 1 - continue
from sha256 import sha_256
CHAIN_FILE = "chain.json"
DEFAULT_MINER = "Miner1"
DEFAULT_AUTHOR = "Zhanetta"
# Task 2 
def hash_record(record: str) -> str:
    return sha_256(record)
def hash_pair(left_hex: str, right_hex: str) -> str:
    return sha_256((left_hex + right_hex).lower())
def merkle_levels(records: list[str]) -> list[list[str]]:
   if not records:
        return [[sha_256("")]]
   level = [hash_record(record) for record in records]
   levels = [level]
   while len(level) > 1:
       if len(level) % 2 == 1:
           level.append(level[-1])
           level = [hash_pair(level[i], level[i + 1]) for i in range(0, len(level), 2)]
           levels.append(level)
           return levels
def merkle_root(records: list[str]) -> str:
    return merkle_levels(records)[-1][0]
def merkle_proof(records: list[str], index: int) -> list[str]:
    if not records or index < 0 or index >= len(records):
        raise ValueError("Invalid records or index")
    proof = []
    position = index
    for level in merkle_levels(records)[:-1]:
        if len(level) % 2 == 1:
            level.append(level[-1])
            if position == len(level) - 1:
                proof.append(level[position + 1], side="right")
            else:
                proof.append(level[position - 1], side="left")
                position //= 2
                return proof
def verify_merkle_proof(leaf_hash: str, proof: list[str], root_hash: str, index: int) -> bool:
    current_hash = leaf_hash     
    for step in proof:
        if step["side"] == "left":
            current_hash = hash_pair(step["hash"], current_hash)
        else:
            current_hash = hash_pair(current_hash, step["hash"])
            return current_hash == root_hash
# Task 3
def header_hash(header: dict) -> str:
    return sha_256(json.dumps(header, sort_keys=True, separators=(',', ':')))
def create_genesis(message: str, author: str = DEFAULT_AUTHOR) -> dict:
    timestamp = int(time.time())
    header = {
        "version": 1,
        "previous_hash": "0" * 64,
        "merkle_root": merkle_root([message]),
        "timestamp": timestamp,
        "author": author
    }
    return {
        "header": header,
        "records": [message],
        "hash": header_hash(header)
    }
def save_chain(chain: list[dict], filename: str = CHAIN_FILE) -> None:
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(chain, f, indent=4, ensure_ascii=False)
def load_chain(filename: str = CHAIN_FILE) -> list[dict]:
    try:
        with open(filename, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError("Invalid chain format: expected a list of blocks")
        return data
    except FileNotFoundError:
        genesis_block = create_genesis("Genesis Block")
        chain = [genesis_block]
        save_chain(chain, filename)
        return chain
# Task 4
def mine(state: dict, miner: str = DEFAULT_MINER) -> dict:
    blocks = state["blocks"]
    previous_block = blocks[-1]
    records = [f"reward -> {miner}: {reward}"] + list(state["pending_records"])
    merkle_root_hash = merkle_root(records)
    nonce = 0
    while True:
        timestamp = int(time.time())
        header = {
            "version": 1,
            "previous_hash": previous_block["hash"],
            "merkle_root": merkle_root_hash,
            "timestamp": timestamp,
            "nonce": nonce,
            "author": miner
        }
        h = header_hash(header)
        if h.startswith("00"):
            block = {
                
                "header": header,
                "records": records,
                "hash": h
            }
            blocks.append(block)
            state["pending_records"].clear()
            return block
        nonce += 1
# Task 5
def verify_block(block: dict, previous_block: dict | None = None, difficulty: int = 2) -> bool:
    header = block.get("header")
    records = block.get("records")
    if previous_block is None:
        if header.get("index") !=0 or header.get("previous_hash") != "0" * 64 :
            return False
    else:
        if header.get("index") != previous_block.get("index") + 1:
            return False
        if header.get("previous_hash") != previous_block.get("hash"):
            return False
        if not block.get("hash").startswith("0" * difficulty):
            return False
    if block.get("hash") != header_hash(header):
        return False
    if header.get("merkle_root") != merkle_root(records):
        return False
    return True
def verify_chain(chain: list[dict], difficulty: int = 2) -> tuple[bool, list[str]]:
    if not chain:
        return False, ["Chain is empty"]
    if not verify_block(chain[0],None, difficulty=difficulty):
        return False, ["Genesis block is invalid"]
    for i in range(1, len(chain)):
        if not verify_block(chain[i], chain[i - 1], difficulty=difficulty):
            return False, [f"Block {i} is invalid"]
    return True, "Blockchain is valid"