# Cyber Lab lokal

Dyklik `Programet/Hape-Projektet-Cybersecurity.cmd`, ose:

```powershell
python Cybersecurity-Projects/web/server.py --open
```

Faqja hapet te http://127.0.0.1:4199. Kërkon vetëm Python 3.10+ dhe shfletues;
nuk instalon paketa dhe nuk lidhet me Ubuntu. Portat e aplikacioneve ekzistuese
mbeten siç janë. Mbylle serverin me Ctrl+C në dritaren e nisjes. Rihapja e
launcher-it përdor instancën ekzistuese, nëse ajo është Cyber Lab.

Katalogu ndërtohet nga README i repos: 69 hyrje aktuale, 43 me kod burimor lokal.
Përshkrimet dhe temat përkthehen nga `translations.json`. Udhëzimet origjinale
në anglisht lexohen brenda faqes. Kërkimi, filtrat, shënimet e përfundimit dhe
projektet e ruajtura funksionojnë në shfletues. Progresi ruhet në localStorage,
vetëm për këtë shfletues dhe adresë; fshirja e të dhënave të faqes e heq progresin.

`Hape-Port-Scanner.cmd` pa argumente hap panelin web. Me argumente ruan scanner-in
C++ ekzistues, p.sh. `Hape-Port-Scanner.cmd -i 127.0.0.1 -p 80-80`.
`Hape-Projektet-Cybersecurity.cmd --menu` ruan menunë e vjetër CMD.

Paneli web kryen lidhje TCP nga Python, pa shell dhe pa pritur banner. Nuk varet
nga build-i C++. Mbështet IP/host, porta të veçanta, lista dhe intervale, maksimumi
256 porta, 32 lidhje për skanim dhe dy skanime njëkohësisht. Pritja është 0.2–3
sekonda. Windows mund të raportojë refuzimin pas rreth 2 sekondash; përdor 3 për
provën CLOSED. FILTERED do të thotë mungesë përgjigjeje brenda afatit, jo provë
e sigurt për firewall. Emri i shërbimit bazohet vetëm te numri i portës.

Laboratori hap vetëm dëgjuesin e vet në `127.0.0.1` me portë të lirë automatike.
Hape, skanoje për OPEN, mbylle, skano të njëjtën portë për CLOSED. Mbyllja e
serverit e mbyll edhe dëgjuesin. Skanimet kryhen vetëm kur shtypet Nis skanimin.
Skano vetëm sisteme të tuat ose me leje. Faqja nuk nis projektet e tjera,
kontejnerët ose instalimet e tyre; ato mbeten aplikacione të pavarura.

Serveri pranon vetëm Host/Origin lokal; asetet dhe dokumentet kanë allowlist.
Markdown shfaqet me nyje DOM, pa ekzekutuar HTML ose kod nga dokumentet.

Verifikimi nga Programet:

```powershell
python -m unittest discover -s Cybersecurity-Projects/web -v
.quality/venv/Scripts/ruff.exe check --config ruff.toml Cybersecurity-Projects/web
node .quality/node_modules/eslint/bin/eslint.js --config .quality/eslint.config.mjs Cybersecurity-Projects/web/app.js
.quality/venv/Scripts/python.exe .quality/check.py
```

Origjinali: [CarterPerez-dev/Cybersecurity-Projects](https://github.com/CarterPerez-dev/Cybersecurity-Projects).
Licenca AGPL-3.0 e repos ruhet.
