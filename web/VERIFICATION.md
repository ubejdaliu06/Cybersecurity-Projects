# Verifikimi — 7 dhjetor 2026

U shtua faqja lokale Cyber Lab te `Cybersecurity-Projects/web`. Katalogu lexon
README e repos dhe shfaq 69 projekte reale, 43 me kod lokal, në katër nivele.
Banner-i origjinal thotë 70; faqja përdor numrin e llogaritur. Përshkrimet dhe
temat e të 69 projekteve janë në shqip. Materialet origjinale mbeten në anglisht.

Para: menu CMD, Explorer dhe scanner CLI. Pas: kërkim, filtra, projekte të
ruajtura, progres në shfletues, lexues me kapituj, dhjetë rrugë karriere, burime
mësimore dhe laborator TCP funksional me eksport JSON. Ndërfaqja është kontrolluar
në 1440×1000, 900×1000 dhe 390×844. Tipografia u rrit pas pamjes së parë;
navigimi mobil i mbyllur nuk mbetet i fokusueshëm jashtë ekranit.

## Testet

- 17 teste `unittest` kaluan: katalogu, parser-i i portave, kufijtë, timeout-et,
  OPEN/CLOSED pa banner, dallimi i gabimit të rrjetit nga timeout, cikli i laboratorit,
  Host/Origin, JSON i gabuar, DNS i pavlefshëm, kufiri i skanimeve, dokumentet,
  traversal/symlink dhe ripërdorimi i serverit ekzistues.
- 34 pohime Playwright kaluan: filtra/kërkim, gjendja bosh, bookmark dhe përfundimi
  pas rifreskimit, kapitujt, kod C++ pa humbur `<uint16_t>`, dhjetë lidhjet e karrierës,
  Back, URL me kllapa, skanim real OPEN → CLOSED në të njëjtën portë lokale,
  shkarkim JSON, refuzim i intervaleve të pavlefshme dhe tepër të mëdha,
  menu mobile, modal/deep link në tablet, reduced motion dhe overflow.
- Dy përgjigje HTTP400 ishin të qëllimshme nga provat e inputeve të pavlefshme.
  Pas rifreskimit final: zero gabime ose paralajmërime në console.
- Ruff dhe ESLint për kodin e ri kaluan. `.quality/check.py` kaloi pa gjetje të reja;
  1,170 gjetjet ekzistuese të tipeve mbeten në baseline, i cili nuk u ndryshua.
- Launcher-i i katalogut dhe scanner-it u provuan mbi instancën ekzistuese;
  hapin faqen përkatëse. Rruga CLI me `--help` gjithashtu u provua.

Skriptet dhe pamjet janë në [output/playwright](../../output/playwright/).
Skripti `cyberlab-smoke.js` rikthen localStorage në gjendjen para provës.
Skanimet e testeve përdorën vetëm loopback dhe dëgjuesin e krijuar nga testi.

## Integrimet

U përdorën Honcho Memory për kontekst dhe vendimin e ruajtur; aftësia MotionSites
për referencën [AXON](https://motionsites.ai/?prompt=axon); aftësia Playwright dhe
CLI i saj për provat/pamjet; Context7 MCP për dokumentacionin Playwright.
Git dhe mjetet ekzistuese Ruff/ESLint/jscpd/Pyrefly u përdorën lokalisht.
U lexua rruga local-only e aftësisë Sites; nuk u regjistrua apo publikua një Site.
GitHub u kontrollua përmes README-ve raw pasi leximi i URL-së tree dështoi.
Nuk u instalua paketë runtime dhe nuk u përdor shërbim me pagesë për gjenerim.

## Përdorimi dhe kufijtë

Dyklik `Hape-Projektet-Cybersecurity.cmd`; adresa është `http://127.0.0.1:4199`.
`Hape-Port-Scanner.cmd` pa argumente hap scanner-in web. Argumentet përdorin C++ CLI.
`Hape-Projektet-Cybersecurity.cmd --menu` hap menunë e vjetër.

Faqja ekzekuton vetëm skanimin TCP dhe dëgjuesin e laboratorit të vet. Projektet
e tjera lexohen/shfletohen; nuk pretendohen të instaluara apo të nisura. Dëgjuesi
mbyllet kur ndalet serveri. Emrat e shërbimeve janë hamendësim nga porta, jo
identifikim i programit. Windows kërkon zakonisht rreth dy sekonda për refuzim;
pritja standarde është tre. DNS përdor resolver-in e sistemit; koha e tij nuk
kontrollohet nga timeout-i TCP. Progresi ruhet vetëm në shfletuesin përkatës.

## Backup dhe rikthimi

Launcher-at origjinalë u kopjuan para editimit te
`Programet/output/cyberlab-before-web/`. Për kthimin e sjelljes së vjetër, ndal
serverin me Ctrl+C dhe kopjo dy launcher-at prej atij folderi mbi emrat përkatës
në Programet. Kodi i ri web mund të mbetet në folder; nuk aktivizohet vetë.
Rikthimi nuk kërkon fshirje projektesh, databazash ose progresi.

Ndryshimet ekzistuese në `main.cpp`, `praktika_tcp.py` dhe SIEM u ruajtën.
Nuk u ndryshuan konfigurimet e Ubuntu, Tailscale, Docker ose portat e aplikacioneve.
Porta 4199 është vetëm për këtë aplikacion të ri lokal. Nuk u krye publikim.
