# 🔗 Link Checker

Tool QA per la verifica automatica di tutti i link presenti in un file HTML o testo. Controlla quali URL rispondono correttamente e quali danno errore (404, timeout, SSL error, connection error), con output immediato e report CSV opzionale.

## Funzionalità

- Estrazione automatica di tutti gli URL da file HTML o testo semplice
- Verifica parallela dei link (velocità configurabile)
- Rilevamento di: 200 OK, 404 Not Found, 301/302 redirect, timeout, SSL error, connection error
- Fallback automatico da HEAD a GET per server incompatibili
- Export report in CSV
- Exit code 1 se ci sono link rotti (integrabile in pipeline CI/CD)

## Utilizzo

```bash
# Installa dipendenze
pip install requests beautifulsoup4

# Controlla tutti i link in una pagina HTML
python3 link_checker.py pagina.html

# Controlla link in un file di testo
python3 link_checker.py links.txt

# Esporta report CSV
python3 link_checker.py pagina.html --export report.csv

# Personalizza timeout e richieste parallele
python3 link_checker.py pagina.html --timeout 10 --workers 20
```

## Esempio output

```
  📄 Analisi: pagina.html
  Trovati 42 link unici — avvio verifica...

  [1/42] ✅ OK 200 — https://www.example.com
  [2/42] ❌ BROKEN 404 — https://www.example.com/pagina-rimossa
  [3/42] ⏱  TIMEOUT — — https://www.slow-server.com
  ...

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  🔗 Link Checker Report
  File   : pagina.html
  Totale : 42 link
  ✅ OK      : 38
  ❌ Broken  : 2
  ⏱  Timeout : 1
  ⚠️  Error   : 1
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

── LINK CON PROBLEMI ────────────────────────────────────────────
  ❌ BROKEN [404] https://www.example.com/pagina-rimossa
  ⏱  TIMEOUT [—]  https://www.slow-server.com
```

## Requisiti

- Python 3.7+
- [requests](https://pypi.org/project/requests/)
- [beautifulsoup4](https://pypi.org/project/beautifulsoup4/)

## Contesto

Progetto Python sviluppato per approfondire il QA testing applicato al web. La verifica dei link rotti è uno dei controlli base in qualsiasi attività di QA su siti web e applicazioni — un caso d'uso diretto e misurabile.
