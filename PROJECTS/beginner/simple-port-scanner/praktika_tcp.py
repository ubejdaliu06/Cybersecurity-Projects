from pathlib import Path
import socket
import subprocess


SCANNER = Path(__file__).parent / "build" / "simplePortScanner.exe"


def prove(port, situation, explanation):
    print("\n" + situation)
    while True:
        answer = input("Parashiko: [1] OPEN  [2] CLOSED  [0] Dil: ").strip().upper()
        if answer == "0":
            raise KeyboardInterrupt
        if answer in ("1", "2", "OPEN", "CLOSED"):
            break
        print("Shkruaj 1, 2 ose 0.")
    guess = "OPEN" if answer in ("1", "OPEN") else "CLOSED"
    print(f"Hape-Port-Scanner.cmd -i 127.0.0.1 -p {port}-{port}", flush=True)
    result = subprocess.run(
        [str(SCANNER), "-i", "127.0.0.1", "-p", f"{port}-{port}"],
        capture_output=True, text=True, timeout=10, check=True,
    )
    print(result.stdout.strip())
    for state in ("OPEN", "CLOSED", "FILTERED"):
        if f"{state.title()} ports: 1" in result.stdout:
            print("Sakte!" if guess == state else f"Ti zgjodhe {guess}. Skaneri mati {state}.")
            print(explanation if state in ("OPEN", "CLOSED") else "Prova kaloi afatin e pritjes.")
            return int(guess == state)
    raise ValueError("Rezultati i skanerit nuk u lexua.")


def practice():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        print(f"Laboratori yt lokal: 127.0.0.1, porta {port}.")
        score = prove(port, "1/3. Porta eshte rezervuar. Programi ende nuk po degjon.",
                      "TCP ka nevoje per nje program qe degjon per lidhje.")
        input("\nShtyp Enter qe ta vesh programin ne degjim.")
        listener.listen(1)
        score += prove(port, "2/3. Programi tani po degjon ne te njejten porte.",
                       "Programi mund te pranoje nje lidhje TCP.")
        input("\nShtyp Enter qe ta mbyllesh programin e proves.")
    score += prove(port, "3/3. Degjuesi u mbyll. IP-ja dhe porta jane po ato.",
                   "Mbyllja e degjuesit ndalon pranimin e lidhjeve te reja.")
    print(f"\nRezultati yt: {score}/3 parashikime te sakta.")


if __name__ == "__main__":
    try:
        practice()
    except (EOFError, KeyboardInterrupt):
        print("\nUshtrimi u mbyll.")
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"Prova u nderpre: {error}")
        raise SystemExit(1)
