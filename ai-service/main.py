import json
from agent import ask_datalens
from utils import log


def main():
    """Boucle terminale avec historique : conserve le contexte entre les questions"""
    print("=== DataLensAI Agent ===")
    print("Tape 'exit' pour quitter\n")

    history = []

    while True:
        question = input("Vous : ").strip()
        if question.lower() == "exit":
            break
        if not question:
            continue

        try:
            resultat = ask_datalens(question, history=history)
            print("\n===== RESULTAT =====")
            print(json.dumps(resultat, indent=2, ensure_ascii=False))
            print("====================\n")

            # Ajoute l'echange a l'historique pour la continuite
            if "error" not in resultat:
                history.append({"role": "user", "content": question})
                history.append({"role": "assistant", "content": json.dumps(resultat, ensure_ascii=False)})
                if len(history) > 10:
                    history = history[-10:]

        except Exception as e:
            log.error(f"Erreur fatale: {e}")
            print(f"\nErreur : {e}\n")


if __name__ == "__main__":
    main()
