# TexCut Optimizer

Application mobile de planification de découpes textiles en une dimension. Elle répartit les pièces commandées sur des longueurs de tissu de largeur fixe, en cherchant à utiliser le moins de longueurs possible et à limiter les chutes. L'interface est en français.

## Idée du projet

Dans un atelier textile, plusieurs commandes demandent des bandes de largeurs différentes. Préparer leurs plans de découpe à la main devient difficile lorsque les quantités augmentent. TexCut permet de saisir le tissu et les commandes, de calculer une répartition, puis de consulter les plans et leurs chutes.

**Exemple :** avec un tissu de 150 cm et des commandes de 3 pièces de 60 cm, 2 pièces de 50 cm et 4 pièces de 40 cm, l'application produit 9 pièces sur 3 longueurs. Elle utilise 440 cm sur 450 cm disponibles : 10 cm de chute totale et 97,78 % d'utilisation.

Le calcul porte uniquement sur la **largeur**. La « longueur fixe » est conservée comme information dans le dossier et le PDF ; elle n'entre pas dans l'optimisation. Le projet ne modélise pas le placement en deux dimensions, les marges de coupe, le sens du tissu ni les défauts de matière.

## Fonctionnalités

- Saisie du tissu, de sa largeur et des commandes : référence, largeur et quantité.
- Choix des unités en centimètres ou millimètres.
- Optimisation avec Google OR-Tools et comparaison avec l'heuristique First Fit Decreasing (FFD).
- Visualisation des plans, de leurs répétitions, de l'utilisation et des chutes.
- Tableau de bord, historique, relance et suppression des optimisations enregistrées.
- Export d'un rapport PDF pour chaque optimisation enregistrée.

Chaque commande est produite exactement dans la quantité demandée. Le statut **optimal** signifie qu'OR-Tools a prouvé qu'aucune solution n'utilise moins de longueurs. Le statut **réalisable** désigne un plan valide sans preuve d'optimalité.

## Technologies et structure

| Partie | Technologies | Emplacement |
| --- | --- | --- |
| Application mobile | Expo, React Native, TypeScript, Expo Router | `mobile/` |
| API | FastAPI, Pydantic, SQLAlchemy | `backend/app/main.py` |
| Optimisation | Google OR-Tools CP-SAT et FFD | `backend/app/optimization/solver.py` |
| Stockage | SQLite | `backend/texcut.db`, créé au démarrage |
| PDF | ReportLab | Route d'export de l'API |

La [modélisation détaillée](docs/modelisation.md) décrit les variables, les contraintes et le comportement en cas de limite de temps.

## Prérequis

- Python 3 et pip, Node.js et npm.
- Un téléphone avec Expo Go, ou un environnement compatible Expo.
- Pour tester sur téléphone : le PC et le téléphone sur le même Wi-Fi, avec le port 8010 accessible.

Sous Fedora :

```bash
sudo dnf install python3 python3-pip nodejs npm git
```

## Installation

```bash
git clone https://github.com/yassineelbarni-u/texcut-optimizer.git
cd texcut-optimizer
python3 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements.txt
npm ci --prefix mobile
```

Créez la configuration mobile et trouvez l'adresse locale du PC :

```bash
cp .env.example mobile/.env
hostname -I
```

Dans `mobile/.env`, renseignez par exemple `EXPO_PUBLIC_API_URL=http://192.168.0.118:8010` si `192.168.0.118` est l'adresse du PC. Utilisez **votre propre adresse** : `localhost` sur le téléphone désigne le téléphone, pas le PC. Le fichier `mobile/.env` reste local et n'est pas envoyé sur GitHub.

## Démarrage

Ouvrez deux terminaux à la racine du projet.

**Terminal 1 — API :**

```bash
./scripts/start-backend.sh
```

L'API écoute sur le port 8010. Vérifiez [son état](http://localhost:8010/api/health) ou ouvrez la [documentation interactive](http://localhost:8010/docs). Pour changer le port, lancez `TEXCUT_PORT=8011 ./scripts/start-backend.sh` et mettez aussi à jour `EXPO_PUBLIC_API_URL`.

**Terminal 2 — application mobile :**

```bash
./scripts/start-mobile.sh
```

Metro affiche un QR code. Sur iPhone, scannez-le avec l'appareil photo pour ouvrir Expo Go. Sur Android, utilisez la fonction de scan d'Expo Go. Sur un iPhone physique, connectez **Expo CLI et Expo Go au même compte Expo** : lancez `cd mobile && npx expo login` sur le PC, puis connectez-vous dans Expo Go sur l'iPhone. `npx expo whoami` affiche le compte utilisé par le PC.

Après une modification de `mobile/.env`, arrêtez Metro avec `Ctrl+C` et relancez-le. Gardez une seule instance de Metro ouverte : sinon Expo propose un autre port, par exemple 8082.

## Utilisation

1. Dans **Optimiser**, saisissez le nom du tissu et sa largeur.
2. Ajoutez les commandes et leurs quantités, puis lancez **Optimiser les découpes**.
3. Consultez les plans, le taux d'utilisation et la chute totale.
4. Utilisez **Comparer FFD et OR-Tools** pour voir les résultats des deux méthodes. Cette comparaison n'est pas ajoutée à l'historique.
5. Retrouvez les calculs enregistrés dans **Historique** et exportez leur PDF.

Les largeurs acceptent au plus **deux décimales en cm** ou **une décimale en mm**. Une largeur de commande doit être positive et ne pas dépasser celle du tissu. La limite est de **300 pièces** par calcul ; la durée maximale demandée au solveur est de **120 secondes**.

## API

| Méthode | Route | Rôle |
| --- | --- | --- |
| `GET` | `/api/health` | Vérifier que l'API répond |
| `POST` | `/api/optimizations` | Calculer et enregistrer une optimisation |
| `POST` | `/api/compare` | Comparer FFD et OR-Tools sans enregistrer |
| `GET` | `/api/optimizations` | Lister l'historique |
| `GET` | `/api/optimizations/{id}` | Consulter un calcul |
| `DELETE` | `/api/optimizations/{id}` | Supprimer définitivement un calcul |
| `GET` | `/api/optimizations/{id}/pdf` | Télécharger le rapport PDF |
| `GET` | `/api/dashboard` | Obtenir les indicateurs du tableau de bord |

Exemple de requête :

```bash
curl -X POST http://localhost:8010/api/optimizations \
  -H 'Content-Type: application/json' \
  -d '{
    "fabric": "Coton",
    "width": 150,
    "unit": "cm",
    "orders": [
      {"reference": "A", "width": 60, "quantity": 3},
      {"reference": "B", "width": 50, "quantity": 2},
      {"reference": "C", "width": 40, "quantity": 4}
    ],
    "time_limit": 10
  }'
```

La réponse contient les données saisies, le statut du solveur, les mesures d'utilisation et les plans de découpe. La base SQLite est créée localement dans `backend/texcut.db`. Pour utiliser une autre base, définissez la variable d'environnement `DATABASE_URL` avant de lancer l'API.

## Tests

```bash
backend/.venv/bin/python -m pytest -q backend/tests
npm --prefix mobile run typecheck
```

Les tests backend couvrent l'exemple, les décimales, la comparaison, les validations, l'historique, la suppression, le PDF et le comportement avec une limite de temps courte.

## Dépannage

| Problème | Vérification |
| --- | --- |
| `Address already in use` sur le port 8010 | Une API tourne déjà. Ouvrez `http://localhost:8010/api/health` avant d'en lancer une autre. |
| Metro propose le port 8082 | Une autre instance occupe 8081. Fermez l'instance inutile avec `Ctrl+C` et scannez le QR code de l'instance conservée. |
| `Fetch failed` / impossible de joindre le serveur | Vérifiez que l'API tourne, que `mobile/.env` contient l'IP actuelle du PC, puis redémarrez Metro. Vérifiez aussi le Wi-Fi commun. |
| Expo Go demande une connexion sur iPhone | Vérifiez que `npx expo whoami` et le profil Expo Go affichent le même compte, puis touchez **Try Again**. |

Sur Fedora, si le téléphone ne peut toujours pas joindre l'API alors que celle-ci répond sur le PC, vous pouvez autoriser temporairement son port : `sudo firewall-cmd --add-port=8010/tcp`.
