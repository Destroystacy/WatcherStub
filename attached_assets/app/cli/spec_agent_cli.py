import os, json, argparse
from app.core.spec_agent import propose_mutations, apply_proposal

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="Generate proposal JSON without applying.")
    ap.add_argument("--apply", action="store_true", help="Apply proposal (requires CUA_SANDBOX=0).")
    args = ap.parse_args()

    proposal = propose_mutations()
    print(json.dumps(proposal, indent=2))

    if args.apply:
        if os.getenv("CUA_SANDBOX", "1") != "0":
            print("CUA_SANDBOX is ON (dry-run mode). Set CUA_SANDBOX=0 to allow apply.")
            return
        result = apply_proposal(proposal)
        print("\n== APPLY RESULT ==")
        print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
