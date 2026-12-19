import struct
K_ = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5,
    0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3,
    0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 
    0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 
    0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967, 
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13,
    0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3,
    0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5,
    0x391c0cb3, 0x4ed8aa98, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208,
    0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2
]
H_INITIAL = [
    0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
    0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19
]
MASK_32 = 0xffffffff
def rotr(val: int, shift: int) -> int:
    val &= MASK_32
    return ((val >> shift) | (val << (32 - shift))) & MASK_32
def pad_message(message: bytes) -> bytes:
    bit_length = len(message) * 8
    buffer = bytearray(message)
    buffer.append(0x80)
    while (len(buffer) * 8) % 512 != 448:
        buffer.append(0x00)
    buffer.extend(struct.pack('>Q', bit_length))
    return bytes(buffer)
def sha_256(payload: bytes | str) -> str:
    data = payload.encode("utf-8") if isinstance(payload, str) else payload
    padded_data = pad_message(data)
    h0, h1, h2, h3, h4, h5, h6, h7 = H_INITIAL
    for offset in range(0, len(padded_data), 64):
        chunk = padded_data[offset:offset + 64]
        w = list(struct.unpack('>16I', chunk)) + [0] * 48
        for i in range(16, 64):
            s0 = rotr(w[i - 15], 7) ^ rotr(w[i - 15], 18) ^ (w[i - 15] >> 3)
            s1 = rotr(w[i - 2], 17) ^ rotr(w[i - 2], 19) ^ (w[i - 2] >> 10)
            w[i] = (w[i - 16] + s0 + w[i - 7] + s1) & MASK_32
        a, b, c, d, e, f, g, h = h0, h1, h2, h3, h4, h5, h6, h7
        for r in range(64):
            S1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25)
            choice = (e & f) ^ (~e & g)
            temp1 = (h + S1 + choice + K_[r] + w[r]) & MASK_32
            S0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22)
            majority = (a & b) ^ (a & c) ^ (b & c)
            temp2 = (S0 + majority) & MASK_32
            h = g
            g = f
            f = e
            e = (d + temp1) & MASK_32
            d = c
            c = b
            b = a
            a = (temp1 + temp2) & MASK_32
        h0 = (h0 + a) & MASK_32
        h1 = (h1 + b) & MASK_32
        h2 = (h2 + c) & MASK_32
        h3 = (h3 + d) & MASK_32
        h4 = (h4 + e) & MASK_32
        h5 = (h5 + f) & MASK_32
        h6 = (h6 + g) & MASK_32
        h7 = (h7 + h) & MASK_32
    return "".join(f"{val:08x}" for val in [h0, h1, h2, h3, h4, h5, h6, h7])