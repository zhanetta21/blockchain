import json
import struct
import time

K_CONSTANTS = [
    0x428A2F98, 0x71374491, 0xB5C0FBCF, 0xE9B5DBA5, 0x3956C25B, 0x59F111F1, 0x923F82A4, 0xAB1C5ED5,
    0xD807AA98, 0x12835B01, 0x243185BE, 0x550C7DC3, 0x72BE5D74, 0x80DEB1FE, 0x9BDC06A7, 0xC19BF174,
    0xE49B69C1, 0xEFBE4786, 0x0FC19DC6, 0x240CA1CC, 0x2DE92C6F, 0x4A7484AA, 0x5CB0A9DC, 0x76F988DA,
    0x983E5152, 0xA831C66D, 0xB00327C8, 0xBF597FC7, 0xC6E00BF3, 0xD5A79147, 0x06CA6351, 0x14292967,
    0x27B70A85, 0x2E1B2138, 0x4D2C6DFC, 0x53380D13, 0x650A7354, 0x766A0ABB, 0x81C2C92E, 0x92722C85,
    0xA2BFE8A1, 0xA81A664B, 0xC24B8B70, 0xC76C51A3, 0xD192E819, 0xD6990624, 0xF40E3585, 0x106AA070,
    0x19A4C116, 0x1E376C08, 0x2748774C, 0x34B0BCB5, 0x391C0CB3, 0x4ED8AA4A, 0x5B9CCA4F, 0x682E6FF3,
    0x748F82EE, 0x78A5636F, 0x84C87814, 0x8CC70208, 0x90BEFFFA, 0xA4506CEB, 0xBEF9A3F7, 0xC67178F2,
]

H_INIT = [
    0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
    0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19,
]

MASK_32 = 0xFFFFFFFF
CHAIN_FILE = "chain.json"
DEFAULT_MINER = "Miner1"
DEFAULT_AUTHOR = "Zhanetta"


def rotr(val: int, shift: int) -> int:
    val &= MASK_32
    return ((val >> shift) | (val << (32 - shift))) & MASK_32


def pad_message(raw: bytes) -> bytes:
    bit_len = len(raw) * 8
    buf = bytearray(raw)
    buf.append(0x80)
    while (len(buf) * 8) % 512 != 448:
        buf.append(0x00)
    buf.extend(struct.pack(">Q", bit_len))
    return bytes(buf)


def sha256_hand(payload: bytes | str) -> str:
    data = payload.encode("utf-8") if isinstance(payload, str) else payload
    padded = pad_message(data)
    h0, h1, h2, h3, h4, h5, h6, h7 = H_INIT

    for offset in range(0, len(padded), 64):
        chunk = padded[offset : offset + 64]
        w = list(struct.unpack(">16I", chunk)) + [0] * 48

        for i in range(16, 64):
            s0 = rotr(w[i - 15], 7) ^ rotr(w[i - 15], 18) ^ (w[i - 15] >> 3)
            s1 = rotr(w[i - 2], 17) ^ rotr(w[i - 2], 19) ^ (w[i - 2] >> 10)
            w[i] = (w[i - 16] + s0 + w[i - 7] + s1) & MASK_32

        a, b, c, d, e, f, g, h = h0, h1, h2, h3, h4, h5, h6, h7

        for rnd in range(64):
            big_s1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25)
            choice = (e & f) ^ ((~e) & MASK_32 & g)
            t1 = (h + big_s1 + choice + K_CONSTANTS[rnd] + w[rnd]) & MASK_32

            big_s0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22)
            majority = (a & b) ^ (a & c) ^ (b & c)
            t2 = (big_s0 + majority) & MASK_32

            h = g
            g = f
            f = e
            e = (d + t1) & MASK_32
            d = c
            c = b
            b = a
            a = (t1 + t2) & MASK_32

        h0 = (h0 + a) & MASK_32
        h1 = (h1 + b) & MASK_32
        h2 = (h2 + c) & MASK_32
        h3 = (h3 + d) & MASK_32
        h4 = (h4 + e) & MASK_32
        h5 = (h5 + f) & MASK_32
        h6 = (h6 + g) & MASK_32
        h7 = (h7 + h) & MASK_32

    return "".join(f"{word:08x}" for word in (h0, h1, h2, h3, h4, h5, h6, h7))


def hash_record(record: str) -> str:
    return sha256_hand(record)


def hash_pair(left_hex: str, right_hex: str) -> str:
    return sha256_hand((left_hex + right_hex).lower())


def merkle_levels(records: list[str]) -> list[list[str]]:
    if not records:
        return [[sha256_hand("")]]
    level = [hash_record(r) for r in records]
    levels = [level]
    while len(level) > 1:
        if len(level) % 2 == 1:
            level = level + [level[-1]]
        level = [hash_pair(level[i], level[i + 1]) for i in range(0, len(level), 2)]
        levels.append(level)
    return levels


def merkle_root(records: list[str]) -> str:
    return merkle_levels(records)[-1][0]


def merkle_proof(records: list[str], index: int) -> list[dict]:
    levels = merkle_levels(records)
    proof = []
    pos = index
    for lvl in levels[:-1]:
        if len(lvl) % 2 == 1:
            lvl = lvl + [lvl[-1]]
        if pos % 2 == 0:
            proof.append({"hash": lvl[pos + 1], "side": "right"})
        else:
            proof.append({"hash": lvl[pos - 1], "side": "left"})
        pos //= 2
    return proof


def verify_proof(record: str, proof: list[dict], expected_root: str) -> bool:
    current = hash_record(record)
    for step in proof:
        if step["side"] == "left":
            current = hash_pair(step["hash"], current)
        else:
            current = hash_pair(current, step["hash"])
    return current == expected_root


def header_hash(header: dict) -> str:
    return sha256_hand(json.dumps(header, sort_keys=True, separators=(",", ":")))


def create_genesis(message: str = "Genesis block", miner: str = DEFAULT_MINER) -> dict:
    header = {
        "index": 0,
        "timestamp": time.time(),
        "previous_hash": "0" * 64,
        "merkle_root": merkle_root([message]),
        "miner": miner,
        "nonce": 0,
    }
    return {"header": header, "hash": header_hash(header), "records": [message]}


def load_chain(filename: str = CHAIN_FILE, miner: str = DEFAULT_MINER) -> dict:
    try:
        with open(filename, "r", encoding="utf-8") as f:
            data = json.load(f)
        if "blocks" not in data or "waiting_records" not in data:
            raise ValueError("Invalid file structure")
        return data
    except FileNotFoundError:
        state = {"blocks": [create_genesis(miner=miner)], "waiting_records": []}
        save_chain(state, filename)
        return state


def save_chain(state: dict, filename: str = CHAIN_FILE) -> None:
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def mine(state: dict, miner: str = DEFAULT_MINER, reward: int = 50) -> dict:
    blocks = state["blocks"]
    prev_block = blocks[-1]
    records = [f"{miner}: {reward}"] + list(state["waiting_records"])
    root = merkle_root(records)

    nonce = 0
    while True:
        header = {
            "index": prev_block["header"]["index"] + 1,
            "timestamp": time.time(),
            "previous_hash": prev_block["hash"],
            "merkle_root": root,
            "miner": miner,
            "nonce": nonce,
        }
        h = header_hash(header)
        if h.startswith("00"):
            block = {"header": header, "hash": h, "records": records}
            blocks.append(block)
            state["waiting_records"] = []
            return block
        nonce += 1


def verify(blocks: list[dict]) -> tuple[bool, str]:
    if not blocks:
        return False, "Chain is empty"
    for i, block in enumerate(blocks):
        header = block.get("header", {})
        records = block.get("records", [])
        if header.get("index") != i:
            return False, f"Block {i}: wrong block number"
        if i == 0:
            if header.get("previous_hash") != "0" * 64:
                return False, f"Block {i}: wrong genesis previous hash"
        else:
            if header.get("previous_hash") != blocks[i - 1].get("hash"):
                return False, f"Block {i}: wrong previous block hash"
        if header.get("merkle_root") != merkle_root(records):
            return False, f"Block {i}: wrong Merkle root"
        if block.get("hash") != header_hash(header):
            return False, f"Block {i}: wrong block hash"
        if i > 0 and not block.get("hash", "").startswith("00"):
            return False, f"Block {i}: hash does not start with 00"
    return True, "Blockchain is valid"


def print_menu(state: dict, filename: str, miner: str, author: str, mode: str = "handmade") -> None:
    print(f"interface: {mode}")
    print("My Blockchain")
    print(f"author: {author}")
    print(f"file: {filename}")
    print(f"Miner: {miner}")
    print(f"Blocks: {len(state['blocks'])}")
    print("1. Add a record")
    print("2. Show records")
    print("3. Mine")
    print("4. Verify")
    print("5. Show blocks and block details")
    print("6. Check a record with a Merkle proof")
    print("0. Exit")


def cli(filename: str = CHAIN_FILE, miner: str = DEFAULT_MINER, author: str = DEFAULT_AUTHOR) -> None:
    while True:
        state = load_chain(filename, miner)
        print_menu(state, filename, miner, author, mode="handmade")
        choice = input("> ").strip()

        if choice == "1":
            rec = input("Record: ").strip()
            if rec:
                state["waiting_records"].append(rec)
                save_chain(state, filename)
                print("Record added.")
        elif choice == "2":
            if not state["waiting_records"]:
                print("No waiting records.")
            else:
                for idx, r in enumerate(state["waiting_records"], 1):
                    print(f"{idx}. {r}")
        elif choice == "3":
            block = mine(state, miner=miner)
            save_chain(state, filename)
            h = block["header"]
            print(
                f"Block: {h['index']} | Records: {len(block['records'])} | "
                f"Merkle root: {h['merkle_root']} | Number: {h['nonce']} | Hash: {block['hash']}"
            )
        elif choice == "4":
            _, status = verify(state["blocks"])
            print(status)
        elif choice == "5":
            for b in state["blocks"]:
                print(json.dumps(b, indent=2, ensure_ascii=False))
        elif choice == "6":
            try:
                b_idx = int(input("Block index: ").strip())
                r_idx = int(input("Record index: ").strip())
                block = state["blocks"][b_idx]
                records = block["records"]
                proof = merkle_proof(records, r_idx)
                ok = verify_proof(records[r_idx], proof, block["header"]["merkle_root"])
                print("Proof:", json.dumps(proof, indent=2))
                print("Valid:", ok)
            except (ValueError, IndexError):
                print("Invalid index.")
        elif choice == "0":
            break
        else:
            print("Unknown option.")


if __name__ == "__main__":
    cli()
