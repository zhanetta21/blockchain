import json
from block import Blockchain
from wallet import Wallet
MENU="""
1.Sign in / create wallet
2.Get the initial balance
3. Translate
4. Stake
5. Create a block
6. Balance
7. Show the chain
8. Check the chain
0. Exit"""
def main():
    chain=Blockchain()
    wallet=None
    while True:
        print(MENU)
        if wallet:
            print(f"Wallet: {wallet.name}| address: {wallet.address}")
            choice=input("Choice:").strip()
            try:
                if choice=="0":
                    break
                elif choice=="1":
                    name=input("Wallet name:").strip()
                    if name.isalnum():
                        wallet=Wallet(name)
                    else:
                        print("Only letters and numbers")
                elif choice=="7":
                    print(json.dumps(chain.blocks,indent=2))
                elif choice=="8":
                    print("Chain is correct"
                    if chain.verify_chain() else "Chain is invalid")
                elif wallet is None:
                    print("Fisrt,choose a wallet")
                elif choice=="2":
                    chain.fauset(wallet)
                    print("Added to the queue. Create a block.")
                elif choice=="3":
                    recipient=input("Recipient's address:").strip()
                    chain.send(wallet,recipient,int(input("The amount:")))
                    print("Transaction in the queue")
                elif choice=="4":
                    chain.send(wallet,wallet.address,int(input("The amount:")),stake=True)
                    print("Stake in the queue")
                elif choice=="5":
                    print("The block has been created:",chain.forge(wallet)["hash"])
                elif choice=="6":
                    print("Available:",chain.balance(wallet.address),"| in stake:",chain.balance(wallet.address,stake=True))
                else:
                    print("There is no such point")
            except ValueError as e:
                print("Error:",e)


if __name__=="__main__":
    main()