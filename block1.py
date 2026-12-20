# Ai(gemini): parts of this code were checked and corrected by AI.
import json
import time
import argparse
# Task 1 - continue
from sha256 import sha_256
CHAIN_FILE = "chain_block.json"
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
            level = level + [level[-1]]
        level = [hash_pair(level[i], level[i + 1]) for i in range(0, len(level), 2)]
        levels.append(level)

    return levels
def merkle_root(records: list[str]) -> str:
	return merkle_levels(records)[-1][0]
def merkle_proof(records: list[str], index: int) -> list[dict[str, str]]:
    if not records or index < 0 or index >= len(records):
        raise ValueError("Invalid records or index")

    proof: list[dict[str, str]] = []
    position = index

    for level in merkle_levels(records)[:-1]:
        if len(level) % 2 == 1:
            level = level + [level[-1]]

        if position % 2 == 0:
            sibling_hash = level[position + 1]
            side = "right"
        else:
            sibling_hash = level[position - 1]
            side = "left"

        proof.append({"side": side, "hash": sibling_hash})
        position //= 2

    return proof


def verify_merkle_proof(
    leaf_hash: str,
    proof: list[dict[str, str]],
    root_hash: str,
    index: int,
) -> bool:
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
        "index": 0,
        "version": 1,
        "previous_hash": "0" * 64,
        "merkle_root": merkle_root([message]),
        "timestamp": timestamp,
        "author": author,
    }
    return {
        "header": header,
        "records": [message],
        "hash": header_hash(header),
    }
def save_chain(chain: list[dict], filename: str = CHAIN_FILE) -> None:
	with open(filename, "w", encoding="utf-8") as f:
		json.dump(chain, f, indent=4, ensure_ascii=False)
def load_chain(filename: str = CHAIN_FILE, author: str = DEFAULT_AUTHOR) -> dict:
    try:
        with open(filename, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        state = {
            "blocks": [create_genesis("Genesis Block", author=author)],
            "pending_records": [],
        }
        save_chain(state, filename)
        return state

    if isinstance(data, list):
        state = {"blocks": data, "pending_records": []}
        save_chain(state, filename)
        return state

    if not isinstance(data, dict) or "blocks" not in data:
        raise ValueError("Invalid chain format: expected dict with 'blocks'")

    if "pending_records" not in data:
        data["pending_records"] = []

    return data
# Task 4
def mine(state: dict, miner: str = DEFAULT_MINER, difficulty: int | str = DEFAULT_DIFFICULTY) -> dict:
    blocks = state["blocks"]
    previous_block = blocks[-1]
    prev_index = previous_block.get("header", {}).get("index", len(blocks) - 1)
    records = [f"reward -> {miner}: {DEFAULT_REWARD}"] + list(state["pending_records"])
    merkle_root_hash = merkle_root(records)
    prefix = difficulty if isinstance(difficulty, str) else "0" * difficulty

    nonce = 0
    while True:
        timestamp = int(time.time())
        header = {
            "index": prev_index + 1,
            "version": 1,
            "previous_hash": previous_block["hash"],
            "merkle_root": merkle_root_hash,
            "timestamp": timestamp,
            "nonce": nonce,
            "author": miner,
        }
        h = header_hash(header)
        if h.startswith(prefix):
            block = {
                "header": header,
                "records": records,
                "hash": h,
            }
            blocks.append(block)
            state["pending_records"].clear()
            return block
        nonce += 1
# Task 5
def verify_block(block: dict, previous_block: dict | None = None, difficulty: int | str = "00") -> bool:
    header = block.get("header")
    if not isinstance(header, dict):
        return False

    records = block.get("records", [])
    block_hash = block.get("hash") or ""
    prefix = difficulty if isinstance(difficulty, str) else "0" * difficulty

    if previous_block is None:
        if header.get("index") != 0 or header.get("previous_hash") != "0" * 64:
            return False
    else:
        prev_header = previous_block.get("header") or {}
        if header.get("index") != prev_header.get("index", -1) + 1:
            return False
        if header.get("previous_hash") != previous_block.get("hash"):
            return False
        if not block_hash.startswith(prefix):
            return False

    if block_hash != header_hash(header):
        return False
    if header.get("merkle_root") != merkle_root(records):
        return False
    return True
def verify_chain(chain: list[dict], difficulty: int | str = "00") -> tuple[bool, list[str]]:
    if not chain:
        return False, ["Chain is empty"]

    errors: list[str] = []

    if not verify_block(chain[0], None, difficulty=difficulty):
        errors.append("Genesis block is invalid")

    for i in range(1, len(chain)):
        if not verify_block(chain[i], chain[i - 1], difficulty=difficulty):
            errors.append(f"Block {i} is invalid")

    if errors:
        return False, errors

    return True, ["Blockchain is valid"]
# Task 6
def print_menu(state: dict, filename: str, miner: str, author: str, difficulty: int) -> None:
    print("\nBlockchain Menu:")
    print("1. Add Record")
    print("2. View Pending Records")
    print("3. Mine Chain")
    print("4. Verify Chain")
    print("5. Print Chain")
    print("6. Verify Merkle Proof")
    print("0. Exit")
def click(filename: str = CHAIN_FILE, miner: str = DEFAULT_MINER, difficulty: int = 2, author: str = DEFAULT_AUTHOR) -> None:
    while True:
        state = load_chain(filename, author=author)
        print_menu(state, filename, miner, author=author, difficulty=difficulty)
        choice = input("Enter your choice (0-6): ").strip()
        if choice == "1":
            record = input("Enter the record to add: ").strip()
            if not record:
                print("Record cannot be empty.")
                continue
            state["pending_records"].append(record)
            save_chain(state, filename)
            print(f"Record added: {record}")
        elif choice == "2":
            if not state["pending_records"]:
                print("No pending records to mine.")
            else:
                for i, record in enumerate(state["pending_records"], 1):
                    print(f"{i}. {record}")
        elif choice == "3":
            if not state["pending_records"]:
                print("No pending records to mine.")
                continue
            block = mine(state, miner, difficulty=difficulty)
            save_chain(state, filename)
            header = block["header"]
            print(
                f"Block #{len(state['blocks']) - 1} | nonce: {header['nonce']} | "
                f"merkle_root: {header['merkle_root']} | hash: {block['hash']}"
            )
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
                record = block["records"][record_index]
                proof = merkle_proof(block["records"], record_index)
                valid = verify_merkle_proof(
                    hash_record(record),
                    proof,
                    block["header"]["merkle_root"],
                    record_index,
                )
                print(
                    f"Merkle proof verification for record {record_index} "
                    f"in block {block_index}: {'Valid' if valid else 'Invalid'}"
                )
            except (IndexError, ValueError) as e:
                print(f"Error: {e}")
        elif choice == "0":
            break
        else:
            print("Invalid choice. Please enter a number between 0 and 6.")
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