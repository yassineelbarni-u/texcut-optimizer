# TexCut Optimizer

Application mobile de découpe textile 1D : Expo/React Native, FastAPI, SQLite et Google OR-Tools. Interface en français.

## Installation sur Fedora

```bash
sudo dnf install python3 python3-pip nodejs npm git
cd ~/texcut-optimizer
python3 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements.txt
npm install --prefix mobile
```

## Démarrage

Terminal 1 :

```bash
cd ~/texcut-optimizer
./scripts/start-backend.sh
```

Swagger : http://localhost:8010/docs ; santé : http://localhost:8010/api/health.

Terminal 2 :

```bash
cd ~/texcut-optimizer
cp .env.example mobile/.env
# Modifier mobile/.env : EXPO_PUBLIC_API_URL=http://IP_LOCALE_DU_PC:8010
./scripts/start-mobile.sh
```

Sur un téléphone Android relié au même Wi-Fi, installer Expo Go puis scanner le QR code affiché. Trouver l'IP du PC avec `hostname -I`. Autoriser le port 8010 dans le pare-feu Fedora si nécessaire : `sudo firewall-cmd --add-port=8010/tcp` (temporaire). L'adresse `localhost` ne fonctionne pas depuis le téléphone. iOS est également pris en charge par Expo Go.

## Tests

```bash
cd ~/texcut-optimizer
backend/.venv/bin/python -m pytest -q backend/tests
npm --prefix mobile run typecheck
```

L'API enregistre les optimisations dans `backend/texcut.db`. Le PDF officiel est généré par `/api/optimizations/{id}/pdf` et ouvert depuis l'application. La suppression est définitive. Voir [la modélisation](docs/modelisation.md).
