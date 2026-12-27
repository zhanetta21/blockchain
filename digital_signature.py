from sha256 import sha_256
def sign_message(message, private_key):
    d,n=private_key
    digest=int(sha_256(message),16)
    return pow(digest,d,n)
def verify_signature(message, signature, public_key):
    try:
        e,n=public_key
        digest=int(sha_256(message),16)
        return pow(signature,e,n)==digest
    except (ValueError, TypeError):
        return False