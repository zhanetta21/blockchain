import secrets
from math import gcd
def is_prime(n,rounds=32):
    if n < 2:
        return False
    small_primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31]
    for p in small_primes:
        if n % p == 0:
            return n == p
        if n%p==0:
            return False
    d=n-1 
    s=0
    while d%2==0:
        d//=2
        s+=1
    for i in range(rounds):
        a=secrets.randbelow(n-3)+2
        x=pow(a,d,n)
        if x==1 or x==n-1:
            continue
        for r in range(s-1):
            x=pow(x,2,n)
            if x==n-1:
                break
        else:
            return False
    return True
def generate_prime(bits=256):
    while True:
        p = secrets.randbits(bits) | (1 << bits - 1) | 1
        if is_prime(p):
            return p
def extended_gcd(a,b):
    if a==0:
        return b,0,1
    g,x,y= extended_gcd(b%a,a)
    return g,y-(b//a)*x,x
def modinv(a, m):
    g, x, y = extended_gcd(a, m)
    if g != 1:
        raise ValueError("Inverse does not exist")
    return x % m
def generate_keypair(bits=256):
    p = generate_prime(bits)
    q = generate_prime(bits)
    n = p * q
    phi = (p - 1) * (q - 1)
    e = 65537
    d = modinv(e, phi)
    return {"public": (e, n), "private": (d, n)}
def encrypt(message, public_key):
    e, n = public_key
    message_int = int.from_bytes(message.encode('utf-8'), 'big')
    if message_int >= n:
        raise ValueError("Message is too long for the key size")
    ciphertext_int = pow(message_int, e, n)
    return ciphertext_int
def decrypt(ciphertext_int, private_key):
    d, n = private_key
    message_int = pow(ciphertext_int, d, n)
    message_length = (message_int.bit_length() + 7) // 8
    message_bytes = message_int.to_bytes(message_length, 'big')
    return message_bytes.decode('utf-8')
if __name__=="__main__":
    keys=generate_keypair()
    c=encrypt("Hello",keys["public"])
    print(decrypt(c,keys["private"]))