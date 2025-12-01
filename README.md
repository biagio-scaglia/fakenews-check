# Verificatore Notizie AI

Sistema di verifica notizie che utilizza **Qwen 3 8B** (tramite Ollama) e web scraping per verificare l'autenticità delle notizie confrontandole con fonti affidabili italiane.

## 🚀 Caratteristiche

- **Verifica automatica** delle notizie tramite AI
- **Web scraping** da fonti affidabili italiane (ANSA, Corriere della Sera, La Repubblica, ecc.)
- **Interfaccia web** React per inserire e verificare notizie
- **Analisi intelligente** con estrazione automatica di parole chiave
- **Confronto multi-fonte** per maggiore affidabilità

## 🛠️ Tecnologie

- **Backend**: Python 3, Flask, BeautifulSoup, Ollama
- **Frontend**: React 18, Axios
- **AI**: Qwen 3 8B (tramite Ollama)

## 📋 Prerequisiti

- Python 3.x
- Node.js e npm
- [Ollama](https://ollama.ai/) installato e configurato
- Modello Qwen 3 8B scaricato: `ollama pull qwen3:8b`

## 🔧 Installazione

### Backend

```bash
cd backend
pip install -r requirements.txt
python app.py
```

Il backend sarà disponibile su `http://localhost:5000`

### Frontend

```bash
cd frontend
npm install
npm start
```

Il frontend sarà disponibile su `http://localhost:3000`

## 📖 Utilizzo

1. Avvia Ollama e assicurati che il modello `qwen3:8b` sia disponibile
2. Avvia il backend Flask
3. Avvia il frontend React
4. Inserisci l'URL o il testo della notizia da verificare
5. Il sistema cercherà corrispondenze su fonti affidabili e fornirà un'analisi

## 📝 Note

Per maggiori dettagli tecnici, consulta `DOCUMENTAZIONE_TECNICA.txt`

