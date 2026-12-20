import argparse
import json
import time
# Task 1 - continue
from sha256 import sha_256
CHAIN_FILE = "chain.json"
DEFAULT_MINER = "Miner1"
DEFAULT_AUTHOR = "Zhanetta"
DEFAULT_DIFFICULTY = "00"
DEFAULT_REWARD = 10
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
def load_chain(filename: str = CHAIN_FILE, author: str = DEFAULT_AUTHOR) -> list[dict]:
    try:
        with open(filename, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError("Invalid chain format: expected a list of blocks")
        return data
    except FileNotFoundError:
        genesis_block = create_genesis("Genesis Block", author=author)
        chain = [genesis_block]
        save_chain(chain, filename)
        return chain
# Task 4
def mine(state: dict, miner: str = DEFAULT_MINER) -> dict:
    blocks = state["blocks"]
    previous_block = blocks[-1]
    records = [f"reward -> {miner}: {DEFAULT_REWARD}"] + list(state["pending_records"])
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
        if h.startswith(DEFAULT_DIFFICULTY):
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
    header = block.get("header, {}")
    records = block.get("records", [])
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
# Task 6
def print_menu(state: dict, filename: str, miner: str, author: str, difficulty: int) -> None:
    print("\nBlockchain Menu:")
    print("1. Add Record")
    print("2. Mine Block")
    print("3. Verify Chain")
    print("4. Print Chain")
    print("5. Exit")
def click(filename: str = CHAIN_FILE, miner: str = DEFAULT_MINER, difficulty: int = 2, author: str = DEFAULT_AUTHOR) -> None:
    while True:
        state = load_chain(filename, author=author)
        print_menu(state, filename, miner, author=author, difficulty=difficulty)
        choice = input("Enter your choice (1-5): ").strip()
        if choice == "1":
            record = input("Enter the record to add: ").strip()
            state["pending_records"].append(record)
            save_chain(state["blocks"], filename)
            print(f"Record added: {record}")
        elif choice == "2":
            if not state["pending_records"]:
                print("No pending records to mine.")
            else:
                for i, record in enumerate(state["pending_records"], 1):
                    print(f"{i}. {record}")
        elif choice == "3":
            block = mine(state, miner)
            save_chain(state["blocks"], filename)
            header = block["header"]
            print(
                f"Block #{len(state['blocks']) - 1} | nonce: {header['nonce']} | "
                f"merkle_root: {header['merkle_root']} | hash: {block['hash']}")
        elif choice == "4":
            ok, message = verify_chain(state["blocks"], difficulty=difficulty)
            print(message)
        elif choice == "5":
            print(json.dumps(state["blocks"], indent=4, ensure_ascii=False))
        elif choice == "6":
            try:
                block_index = int(input("Enter the block index to verify: ").strip())
                record_index = int(input("Enter the record index to verify: ").strip())
                block = state["blocks"][block_index]
                records = block["records"][record_index]
                proof = merkle_proof(block["records"], record_index)
                valid = verify_merkle_proof(hash_record(records), proof, block["header"]["merkle_root"], record_index)
                print(f"Merkle proof verification for record {record_index} in block {block_index}: {'Valid' if valid else 'Invalid'}")
            except (IndexError, ValueError) as e:
                print(f"Error: {e}")
        elif choice == "0":
            break
        else:
            print("Invalid choice. Please enter a number between 1 and 5.")
def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Blockchain CLI")
    parser.add_argument("--filename", type=str, default=CHAIN_FILE, help="Path to the blockchain file")
    parser.add_argument("--miner", type=str, default=DEFAULT_MINER, help="Miner name")
    parser.add_argument("--difficulty", type=int, default=2, help="Mining difficulty (number of leading zeros)")
    parser.add_argument("--author", type=str, default=DEFAULT_AUTHOR, help="Author name")
    return parser.parse_args()
if __name__ == "__main__":
    args = parse_arguments()
    click(filename=args.filename, miner=args.miner, difficulty=args.difficulty, author=args.author)       